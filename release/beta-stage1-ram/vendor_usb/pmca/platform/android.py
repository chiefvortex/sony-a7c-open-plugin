import binascii
import io
from xml.dom import minidom

from .backend import *
from ..apk import *

class AndroidInterface:
 def __init__(self, backend):
  self.backend = backend

 def installApk(self, apkFile):
  apk = ApkParser(apkFile)

  # Mount android data partition
  dataDir = self.backend.mountAndroidData()
  commitBackup = False

  # Patch packages.xml
  xmlFile = dataDir + '/system/packages.xml'
  xmlData = io.BytesIO()
  self.backend.readFile(xmlFile, xmlData)
  xmlData = self.patchXml(xmlData.getvalue(), apk.getPackageName(), apk.getCert())
  if xmlData:
   self.backend.writeFile(xmlFile, io.BytesIO(xmlData))
   commitBackup = True

  # Write apk
  i = 0
  while True:
   path = '%s/app/app-%d.apk' % (dataDir, i)
   try:
    self.backend.readFile(path, io.BytesIO())
   except:
    break
   i += 1
  apkFile.seek(0)
  self.backend.writeFile(path, apkFile)

  # Unmount android data partition
  self.backend.unmountAndroidData(commitBackup)

 def patchXml(self, xmlData, packageName, certKey):
  if isinstance(xmlData, (bytearray, memoryview)):
   xmlData = bytes(xmlData)
  if not isinstance(xmlData, bytes) or b'\x00' in xmlData or b'<!DOCTYPE' in xmlData:
   return _patchXmlFallback(xmlData, packageName, certKey)

  pkgBytes = packageName.encode('utf-8')
  if (pkgBytes and pkgBytes not in xmlData and b'&' not in xmlData
    and (packageName.isascii() or b'encoding=' not in xmlData[:128].lower())
    and (b'<sigs' in xmlData or b'<package' not in xmlData)):
   _expat.ParserCreate().Parse(xmlData, True)
   return None

  parser = _expat.ParserCreate()
  parser.ordered_attributes = True
  declSeen = False
  declEnc = None
  declSt = -1
  seenPkgs = set()
  certKeys = {}
  targetDefined = []
  firstDepCert = {}
  curPkg = None
  pkgDepth = 0
  sigsSeen = False
  inSigs = 0
  targetFound = False
  pkgStart = -1
  pkgAttrs = None
  sigsStart = -1
  sigsEnd = -1

  def onDecl(version, encoding, standalone):
   nonlocal declSeen, declEnc, declSt
   if version != '1.0' or (encoding is not None and encoding.lower() not in ('utf-8', 'utf8')):
    raise _XmlFallback()
   declSeen = True
   declEnc = encoding
   declSt = standalone

  def onDoctype(*args):
   raise _XmlFallback()

  def onStart(tag, attrs):
   nonlocal curPkg, pkgDepth, sigsSeen, inSigs, targetFound, pkgStart, pkgAttrs, sigsStart
   if curPkg is not None:
    pkgDepth += 1
    if inSigs:
     if tag == 'cert':
      nAttr = len(attrs)
      if nAttr == 2 and attrs[0] == 'index':
       idx = int(attrs[1])
       if idx not in firstDepCert:
        firstDepCert[idx] = (parser.CurrentByteIndex, {'index': attrs[1]}, curPkg == packageName)
      elif nAttr == 4 and attrs[0] == 'index' and attrs[2] == 'key':
       idx = int(attrs[1])
       certKeys[idx] = attrs[3]
       if curPkg == packageName:
        targetDefined.append(idx)
      else:
       d = dict(zip(attrs[::2], attrs[1::2]))
       idx = int(d.get('index', ''))
       if 'key' in d:
        certKeys[idx] = d['key']
        if curPkg == packageName:
         targetDefined.append(idx)
       elif idx not in firstDepCert:
        firstDepCert[idx] = (parser.CurrentByteIndex, d, curPkg == packageName)
     elif tag == 'sigs':
      inSigs += 1
    elif not sigsSeen and tag == 'sigs':
     sigsSeen = True
     inSigs = 1
     if curPkg == packageName:
      sigsStart = parser.CurrentByteIndex
    elif tag == 'package':
     raise _XmlFallback()
   elif tag == 'package':
    if attrs and attrs[0] == 'name':
     name = attrs[1]
    else:
     name = ''
     for i in range(0, len(attrs), 2):
      if attrs[i] == 'name':
       name = attrs[i + 1]
       break
    if name in seenPkgs:
     raise _XmlFallback()
    seenPkgs.add(name)
    curPkg = name
    pkgDepth = 1
    sigsSeen = False
    inSigs = 0
    if name == packageName:
     targetFound = True
     pkgStart = parser.CurrentByteIndex
     pkgAttrs = dict(zip(attrs[::2], attrs[1::2]))

  def onEnd(tag):
   nonlocal curPkg, pkgDepth, inSigs, sigsEnd
   if curPkg is not None:
    if inSigs and tag == 'sigs':
     inSigs -= 1
     if not inSigs and curPkg == packageName:
      endPos = parser.CurrentByteIndex
      if xmlData[endPos:endPos + 2] == b'</':
       endPos = xmlData.index(b'>', endPos) + 1
      sigsEnd = endPos
    pkgDepth -= 1
    if not pkgDepth:
     if not sigsSeen:
      raise _XmlFallback()
     curPkg = None

  parser.XmlDeclHandler = onDecl
  parser.StartDoctypeDeclHandler = onDoctype
  parser.StartElementHandler = onStart
  parser.EndElementHandler = onEnd
  try:
   parser.Parse(xmlData, True)
  except _XmlFallback:
   return _patchXmlFallback(xmlData, packageName, certKey)

  if not targetFound:
   return None

  nextIdx = max(certKeys.keys()) + 1
  pkgEnd = _findTagEnd(xmlData, pkgStart)
  pkgAttrs['version'] = '0'
  newPkgOpen = b'<package' + b''.join(
   b' ' + k.encode('utf-8') + b'="' + _escapeAttr(v) + b'"' for k, v in pkgAttrs.items()
  ) + b'>'
  newSigs = b'<sigs count="1"><cert index="%d" key="' % nextIdx + binascii.hexlify(certKey) + b'"/></sigs>'
  edits = [(pkgStart, pkgEnd, newPkgOpen), (sigsStart, sigsEnd, newSigs)]

  patchedDep = set()
  for idx in targetDefined:
   if idx not in patchedDep and idx in firstDepCert:
    patchedDep.add(idx)
    depStart, depAttrs, inTarget = firstDepCert[idx]
    if not inTarget:
     depEnd = _findTagEnd(xmlData, depStart)
     depAttrs['key'] = certKeys[idx]
     suffix = b'/>' if xmlData[depEnd - 2:depEnd] == b'/>' else b'>'
     depBytes = b'<cert' + b''.join(
      b' ' + k.encode('utf-8') + b'="' + _escapeAttr(v) + b'"' for k, v in depAttrs.items()
     ) + suffix
     edits.append((depStart, depEnd, depBytes))

  edits.sort(key=lambda e: e[0])
  cursor = 3 if xmlData.startswith(b'\xef\xbb\xbf') else 0
  chunks = []
  if not declSeen:
   chunks.append(b'<?xml version="1.0" encoding="utf-8"?>')
  elif declEnc is None:
   declEnd = xmlData.index(b'?>', cursor) + 2
   st = b' standalone="yes"' if declSt == 1 else (b' standalone="no"' if declSt == 0 else b'')
   chunks.append(b'<?xml version="1.0" encoding="utf-8"' + st + b'?>')
   cursor = declEnd
  for s, e, rep in edits:
   chunks.append(xmlData[cursor:s])
   chunks.append(rep)
   cursor = e
  chunks.append(xmlData[cursor:])
  return b''.join(chunks)


from xml.etree import ElementTree as _ET
from xml.parsers import expat as _expat


class _XmlFallback(Exception):
 pass


def _findTagEnd(data, pos):
 q = 0
 i = pos
 while True:
  b = data[i]
  if q:
   if b == q:
    q = 0
  elif b == 34 or b == 39:
   q = b
  elif b == 62:
   return i + 1
  i += 1


def _escapeAttr(val):
 if '&' in val:
  val = val.replace('&', '&amp;')
 if '"' in val:
  val = val.replace('"', '&quot;')
 if '<' in val:
  val = val.replace('<', '&lt;')
 if '>' in val:
  val = val.replace('>', '&gt;')
 if '\n' in val:
  val = val.replace('\n', '&#10;')
 if '\r' in val:
  val = val.replace('\r', '&#13;')
 if '\t' in val:
  val = val.replace('\t', '&#9;')
 return val.encode('utf-8')


def _patchXmlFallback(xmlData, packageName, certKey):
 root = _ET.fromstring(xmlData)
 pkgByName = {}
 certKeys = {}
 defIdxs = {}
 depCerts = {}
 for pkg in root.iter('package'):
  name = pkg.get('name', '')
  pkgByName[name] = pkg
  sigs = next((s for s in pkg.iter('sigs')), None)
  if sigs is None:
   raise IndexError('list index out of range')
  for cert in sigs.iter('cert'):
   idx = int(cert.get('index', ''))
   if 'key' in cert.attrib:
    certKeys[idx] = cert.get('key', '')
    defIdxs.setdefault(name, []).append(idx)
   else:
    depCerts.setdefault(idx, []).append(cert)

 if packageName in pkgByName:
  pkg = pkgByName[packageName]
  pkg.set('version', '0')
  oldSigs = next(pkg.iter('sigs'))
  newSigs = _ET.Element('sigs', {'count': '1'})
  newSigs.tail = oldSigs.tail
  _ET.SubElement(newSigs, 'cert', {
   'index': str(max(certKeys.keys()) + 1),
   'key': binascii.hexlify(certKey).decode('ascii'),
  })
  for parent in pkg.iter():
   children = list(parent)
   if oldSigs in children:
    parent[children.index(oldSigs)] = newSigs
    break
  for idx in defIdxs.get(packageName, []):
   for e in depCerts.get(idx, [])[:1]:
    e.set('key', certKeys[idx])
  return b'<?xml version="1.0" encoding="utf-8"?>' + _ET.tostring(root, encoding='utf-8')
 return None
