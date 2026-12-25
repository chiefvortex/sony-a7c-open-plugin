import struct

def AXMLPrinter(*args, **kwargs):
 from axmlparserpy.axmlprinter import AXMLPrinter as _AXMLPrinter
 return _AXMLPrinter(*args, **kwargs)

class ContentInfo:
 @staticmethod
 def load(*args, **kwargs):
  from asn1crypto.cms import ContentInfo as _ContentInfo
  return _ContentInfo.load(*args, **kwargs)
from xml.dom import minidom
from zipfile import ZipFile

class ApkParser:
 def __init__(self, file):
  self._file = ZipFile(file)

 def getManifest(self):
  return minidom.parseString(AXMLPrinter(self._file.read('AndroidManifest.xml')).getBuff())

 def getPackageName(self):
  return self.getManifest().documentElement.getAttribute('package')

 def getVersionCode(self):
  if getattr(self, '_manifest', None) is not None:
   return int(self._manifest.documentElement.getAttribute('android:versionCode'))
  meta = self._getAxmlMeta()
  if meta is not None and meta[1] is not None:
   return meta[1]
  self._manifest = self.getManifest()
  return int(self._manifest.documentElement.getAttribute('android:versionCode'))

 def getVersionName(self):
  if getattr(self, '_manifest', None) is not None:
   return self._manifest.documentElement.getAttribute('android:versionName')
  meta = self._getAxmlMeta()
  if meta is not None:
   return meta[2]
  self._manifest = self.getManifest()
  return self._manifest.documentElement.getAttribute('android:versionName')

 def getMinSdkVersion(self):
  if getattr(self, '_manifest', None) is not None:
   return int(self._manifest.documentElement.getElementsByTagName('uses-sdk')[0].getAttribute('android:minSdkVersion'))
  meta = self._getAxmlMeta()
  if meta is not None and meta[3] is not None:
   return meta[3]
  self._manifest = self.getManifest()
  return int(self._manifest.documentElement.getElementsByTagName('uses-sdk')[0].getAttribute('android:minSdkVersion'))

 def _getAxmlMeta(self):
  if not hasattr(self, '_axmlMeta'):
   self._axmlMeta = self._parseAxmlMeta(self._file.read('AndroidManifest.xml'))
  return self._axmlMeta

 @staticmethod
 def _parseAxmlMeta(data):
  if not isinstance(data, (bytes, bytearray, memoryview)) or len(data) < 8:
   return None
  if isinstance(data, memoryview):
   data = bytes(data)
  xmlType, xmlHdrSize, xmlSize = struct.unpack_from('<HHI', data, 0)
  if xmlType != 0x0003 or xmlHdrSize < 8 or xmlSize > len(data) or xmlHdrSize > xmlSize:
   return None

  poolPos = -1
  poolOffsetsPos = 0
  strCount = 0
  stringsBase = 0
  poolEnd = 0
  isUtf8 = False
  strCache = {}

  def getStr(idx):
   if idx in strCache:
    return strCache[idx]
   if idx < 0 or idx >= strCount:
    return None
   sOff = struct.unpack_from('<I', data, poolOffsetsPos + idx * 4)[0]
   p = stringsBase + sOff
   if isUtf8:
    if p >= poolEnd:
     return None
    b0 = data[p]
    p += 2 if (b0 & 0x80) else 1
    if p >= poolEnd:
     return None
    b1 = data[p]
    p += 1
    if b1 & 0x80:
     if p >= poolEnd:
      return None
     bLen = ((b1 & 0x7F) << 8) | data[p]
     p += 1
    else:
     bLen = b1
    end = p + bLen
    if end > poolEnd:
     return None
    try:
     val = data[p:end].decode('utf-8')
    except UnicodeDecodeError:
     return None
   else:
    if p + 2 > poolEnd:
     return None
    uLen = struct.unpack_from('<H', data, p)[0]
    p += 2
    if uLen & 0x8000:
     if p + 2 > poolEnd:
      return None
     uLen = ((uLen & 0x7FFF) << 16) | struct.unpack_from('<H', data, p)[0]
     p += 2
    end = p + uLen * 2
    if end > poolEnd:
     return None
    try:
     val = data[p:end].decode('utf-16-le')
    except UnicodeDecodeError:
     return None
   strCache[idx] = val
   return val

  resIds = ()
  nsMap = {}
  seenManifest = False
  pkg = ''
  verCode = None
  verName = ''
  minSdk = None

  pos = xmlHdrSize
  while pos < xmlSize:
   if pos + 8 > xmlSize:
    return None
   cType, cHdrSize, cSize = struct.unpack_from('<HHI', data, pos)
   if cHdrSize < 8 or cSize < cHdrSize or pos + cSize > xmlSize:
    return None

   if cType == 0x0001:
    if cHdrSize < 28 or poolPos >= 0:
     return None
    strCount, _styleCount, flags, stringsStart, _stylesStart = struct.unpack_from('<IIIII', data, pos + 8)
    if cHdrSize + strCount * 4 > cSize or stringsStart > cSize:
     return None
    poolPos = pos
    poolOffsetsPos = pos + cHdrSize
    stringsBase = pos + stringsStart
    poolEnd = pos + cSize
    isUtf8 = bool(flags & 0x0100)

   elif cType == 0x0180:
    count = (cSize - cHdrSize) // 4
    resIds = struct.unpack_from('<%dI' % count, data, pos + cHdrSize) if count > 0 else ()

   elif cType == 0x0100:
    if cSize >= 24 and poolPos >= 0:
     prefixIdx, uriIdx = struct.unpack_from('<II', data, pos + 16)
     prefixStr = getStr(prefixIdx)
     if prefixStr is not None:
      nsMap[uriIdx] = prefixStr

   elif cType == 0x0102:
    if poolPos < 0 or cHdrSize < 16 or cHdrSize + 20 > cSize:
     return None
    extPos = pos + cHdrSize
    _elemNs, elemNameIdx, attrStart, attrSize, attrCount = struct.unpack_from('<IIHHH', data, extPos)
    if attrSize < 20 or extPos + attrStart + attrCount * attrSize > pos + cSize:
     return None
    tagName = getStr(elemNameIdx)
    if tagName is None:
     return None

    if not seenManifest:
     if tagName != 'manifest':
      return None
     seenManifest = True
     aPos = extPos + attrStart
     for _ in range(attrCount):
      aNs, aNameIdx, aRawIdx, _tvSize, _tvZero, aType, aData = struct.unpack_from('<IIIHBBI', data, aPos)
      aPos += attrSize
      resId = resIds[aNameIdx] if aNameIdx < len(resIds) else 0
      target = None
      if resId == 0x0101021b:
       target = 'vc'
      elif resId == 0x0101021c:
       target = 'vn'
      elif resId == 0:
       aName = getStr(aNameIdx)
       if aName is None:
        return None
       if aNs != 0xFFFFFFFF:
        pfx = nsMap.get(aNs)
        if pfx is None and getStr(aNs) == 'http://schemas.android.com/apk/res/android':
         pfx = 'android'
        full = (pfx + ':' + aName) if pfx else aName
       else:
        full = aName
       if full == 'package':
        target = 'pkg'
       elif full == 'android:versionCode':
        target = 'vc'
       elif full == 'android:versionName':
        target = 'vn'
      if target is not None:
       if aType == 0x03:
        sVal = getStr(aRawIdx if aRawIdx != 0xFFFFFFFF else aData)
        if sVal is None:
         return None
        if target == 'pkg':
         pkg = sVal
        elif target == 'vn':
         verName = sVal
        else:
         try:
          verCode = int(sVal)
         except ValueError:
          return None
       elif aType == 0x10:
        iVal = aData - 0x100000000 if aData >= 0x80000000 else aData
        if target == 'vc':
         verCode = iVal
        elif target == 'vn':
         verName = str(iVal)
        else:
         pkg = str(iVal)
       else:
        return None

    elif tagName == 'uses-sdk':
     aPos = extPos + attrStart
     for _ in range(attrCount):
      aNs, aNameIdx, aRawIdx, _tvSize, _tvZero, aType, aData = struct.unpack_from('<IIIHBBI', data, aPos)
      aPos += attrSize
      resId = resIds[aNameIdx] if aNameIdx < len(resIds) else 0
      isMinSdk = (resId == 0x0101020c)
      if not isMinSdk and resId == 0:
       aName = getStr(aNameIdx)
       if aName is None:
        return None
       if aNs != 0xFFFFFFFF:
        pfx = nsMap.get(aNs)
        if pfx is None and getStr(aNs) == 'http://schemas.android.com/apk/res/android':
         pfx = 'android'
        full = (pfx + ':' + aName) if pfx else aName
       else:
        full = aName
       isMinSdk = (full == 'android:minSdkVersion')
      if isMinSdk:
       if aType == 0x10:
        minSdk = aData - 0x100000000 if aData >= 0x80000000 else aData
       elif aType == 0x03:
        sVal = getStr(aRawIdx if aRawIdx != 0xFFFFFFFF else aData)
        if sVal is None:
         return None
        try:
         minSdk = int(sVal)
        except ValueError:
         return None
       else:
        return None
     break

   pos += cSize

  if not seenManifest:
   return None
  return pkg, verCode, verName, minSdk

 @staticmethod
 def _readDerTlv(data, pos, limit):
  if pos + 2 > limit:
   return None
  tag = data[pos]
  if (tag & 0x1F) == 0x1F:
   return None
  b1 = data[pos + 1]
  if b1 < 0x80:
   vStart = pos + 2
   vEnd = vStart + b1
  elif b1 == 0x80:
   return None
  else:
   nLen = b1 & 0x7F
   vStart = pos + 2 + nLen
   if nLen > 4 or vStart > limit or data[pos + 2] == 0:
    return None
   length = int.from_bytes(data[pos + 2:vStart], 'big')
   if length < 0x80:
    return None
   vEnd = vStart + length
  if vEnd > limit:
   return None
  return tag, vStart, vEnd

 @classmethod
 def _extractPkcs7Certs(cls, data):
  if not isinstance(data, (bytes, bytearray, memoryview)):
   return None
  if not isinstance(data, bytes):
   data = bytes(data)
  total = len(data)
  readTlv = cls._readDerTlv
  outer = readTlv(data, 0, total)
  if outer is None or outer[0] != 0x30 or outer[2] != total:
   return None
  oid = readTlv(data, outer[1], total)
  if oid is None or oid[0] != 0x06 or data[oid[1]:oid[2]] != b'\x2a\x86\x48\x86\xf7\x0d\x01\x07\x02':
   return None
  ctx0 = readTlv(data, oid[2], total)
  if ctx0 is None or ctx0[0] != 0xA0 or ctx0[2] != total:
   return None
  sd = readTlv(data, ctx0[1], ctx0[2])
  if sd is None or sd[0] != 0x30 or sd[2] != ctx0[2]:
   return None
  sdEnd = sd[2]
  ver = readTlv(data, sd[1], sdEnd)
  if ver is None or ver[0] != 0x02:
   return None
  dig = readTlv(data, ver[2], sdEnd)
  if dig is None or dig[0] != 0x31:
   return None
  enc = readTlv(data, dig[2], sdEnd)
  if enc is None or enc[0] != 0x30:
   return None
  certsField = readTlv(data, enc[2], sdEnd)
  if certsField is None or certsField[0] != 0xA0:
   return None
  certs = []
  cPos = certsField[1]
  cLimit = certsField[2]
  while cPos < cLimit:
   certTlv = readTlv(data, cPos, cLimit)
   if certTlv is None or certTlv[0] != 0x30:
    return None
   tbs = readTlv(data, certTlv[1], certTlv[2])
   if tbs is None or tbs[0] != 0x30:
    return None
   alg = readTlv(data, tbs[2], certTlv[2])
   if alg is None or alg[0] != 0x30:
    return None
   sig = readTlv(data, alg[2], certTlv[2])
   if sig is None or sig[0] != 0x03 or sig[2] != certTlv[2]:
    return None
   certs.append(data[cPos:certTlv[2]])
   cPos = certTlv[2]
  nextField = readTlv(data, certsField[2], sdEnd)
  if nextField is None:
   return None
  if nextField[0] == 0xA1:
   nextField = readTlv(data, nextField[2], sdEnd)
   if nextField is None:
    return None
  if nextField[0] != 0x31 or nextField[2] != sdEnd:
   return None
  return certs

 def _getCerts(self):
  certs = getattr(self, '_certsCache', None)
  if certs is None:
   found = []
   for info in self._file.infolist():
    if info.filename.startswith('META-INF/') and info.filename.endswith('.RSA'):
     raw = self._file.read(info)
     extracted = self._extractPkcs7Certs(raw)
     if extracted is not None:
      found.extend(extracted)
     else:
      for cert in ContentInfo.load(raw)['content']['certificates']:
       found.append(cert.dump())
   certs = tuple(found)
   self._certsCache = certs
  return iter(certs)

 def getCert(self):
  certs = getattr(self, '_certsCache', None)
  if certs is None:
   certs = tuple(self._getCerts())
  if len(certs) != 1:
   raise Exception('Cannot read certificate')
  return certs[0]
