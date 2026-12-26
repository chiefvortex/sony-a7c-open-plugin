"""Methods for reading and writing spk files"""

try:
 from Cryptodome.Cipher import AES
 from Cryptodome.PublicKey import RSA
 from Cryptodome.Util.number import bytes_to_long, long_to_bytes
except ImportError:
 from Crypto.Cipher import AES
 from Crypto.PublicKey import RSA
 from Crypto.Util.number import bytes_to_long, long_to_bytes

from . import constants
from . import util
from ..util import *

SpkHeader = Struct('SpkHeader', [
 ('magic', Struct.STR % 4),
 ('keyOffset', Struct.INT32),
])
spkHeaderMagic = b'1spk'

SpkKeyHeader = Struct('SpkKeyHeader', [
 ('keySize', Struct.INT32),
])

_SPK_HDR_UNPACK = struct.Struct('<4sI').unpack_from
_SPK_KEY_UNPACK = struct.Struct('<I').unpack_from
_RSA_KEY_CACHE = {}
_SPK_ORIG_FNS = None

def parse(data):
 """Parses an spk file

 Returns:
  The contained apk data
 """
 global _SPK_ORIG_FNS
 if _SPK_ORIG_FNS is None:
  pcCode = getattr(parseContainer, '__code__', None)
  dkCode = getattr(decryptKey, '__code__', None)
  ddCode = getattr(decryptData, '__code__', None)
  srcFile = parse.__code__.co_filename
  if (pcCode is not None and dkCode is not None and ddCode is not None
    and pcCode.co_filename == srcFile and pcCode.co_name == 'parseContainer'
    and dkCode.co_filename == srcFile and dkCode.co_name == 'decryptKey'
    and ddCode.co_filename == srcFile and ddCode.co_name == 'decryptData'):
   _SPK_ORIG_FNS = (parseContainer, decryptKey, decryptData)

 if _SPK_ORIG_FNS is None or (parseContainer, decryptKey, decryptData) != _SPK_ORIG_FNS:
  encryptedKey, encryptedData = parseContainer(data)
  key = decryptKey(encryptedKey)
  return decryptData(key, encryptedData)

 try:
  mv = memoryview(data)
 except TypeError:
  encryptedKey, encryptedData = parseContainer(data)
  key = decryptKey(encryptedKey)
  return decryptData(key, encryptedData)
 if not mv.c_contiguous:
  mv = memoryview(mv.tobytes())
 elif mv.itemsize != 1:
  mv = mv.cast('B')

 totalLen = len(mv)
 if totalLen < 8 or SpkHeader.size != 8 or SpkKeyHeader.size != 4:
  encryptedKey, encryptedData = parseContainer(data)
  key = decryptKey(encryptedKey)
  return decryptData(key, encryptedData)

 magic, keyRelOff = _SPK_HDR_UNPACK(mv, 0)
 if magic != spkHeaderMagic:
  raise Exception('Wrong magic')
 keyHdrOff = 8 + keyRelOff
 if keyHdrOff + 4 > totalLen:
  encryptedKey, encryptedData = parseContainer(data)
  key = decryptKey(encryptedKey)
  return decryptData(key, encryptedData)
 keySize = _SPK_KEY_UNPACK(mv, keyHdrOff)[0]
 keyStart = keyHdrOff + 4
 dataOffset = keyStart + keySize
 if dataOffset > totalLen:
  encryptedKey, encryptedData = parseContainer(data)
  key = decryptKey(encryptedKey)
  return decryptData(key, encryptedData)

 encKey = bytes(mv[keyStart:dataOffset])
 encData = mv[dataOffset:]

 exp = constants.rsaExponent
 mod = constants.rsaModulus
 cacheKey = (encKey, exp, mod)
 key = _RSA_KEY_CACHE.get(cacheKey)
 if key is None:
  encInt = int.from_bytes(encKey, 'big')
  if encInt >= mod:
   key = decryptKey(encKey)
  else:
   decInt = pow(encInt, exp, mod)
   key = b'\x00' if decInt == 0 else decInt.to_bytes((decInt.bit_length() + 7) >> 3, 'big')
  if len(_RSA_KEY_CACHE) >= 64:
   _RSA_KEY_CACHE.pop(next(iter(_RSA_KEY_CACHE)))
  _RSA_KEY_CACHE[cacheKey] = key

 encTotal = len(encData)
 if encTotal == 0:
  return b''
 blockSize = constants.blockSize
 padSize = constants.paddingSize
 stride = blockSize + padSize
 if blockSize <= 0 or padSize <= 0 or (encTotal & 15) != 0:
  return decryptData(key, bytes(encData))

 aes = AES.new(key, AES.MODE_ECB)
 out = bytearray(encTotal)
 outMv = memoryview(out)
 readOff = 0
 writePos = 0
 useOut = True
 while readOff < encTotal:
  endOff = readOff + stride
  if endOff > encTotal:
   endOff = encTotal
  cLen = endOff - readOff
  chunkMv = encData[readOff:endOff]
  if useOut:
   try:
    aes.decrypt(chunkMv, output=outMv[writePos:writePos + cLen])
   except TypeError:
    useOut = False
  if not useOut:
   try:
    dec = aes.decrypt(chunkMv)
   except TypeError:
    dec = aes.decrypt(bytes(chunkMv))
   if len(dec) != cLen:
    outMv.release()
    return decryptData(key, bytes(encData))
   outMv[writePos:writePos + cLen] = dec
  pad = out[writePos + cLen - 1]
  keep = 0 if pad == 0 else (cLen - pad if pad < cLen else 0)
  writePos += keep
  readOff = endOff
 outMv.release()
 del out[writePos:]
 return bytes(out)

def dump(data):
 """Builds an spk file containing the apk data specified"""
 encryptedKey = constants.sampleSpkKey
 key = decryptKey(encryptedKey)
 encryptedData = encryptData(key, data)
 return dumpContainer(encryptedKey, encryptedData)

def isSpk(data):
 return len(data) >= SpkHeader.size and SpkHeader.unpack(data).magic == spkHeaderMagic

def parseContainer(data):
 """Parses an spk file

 Returns:
  ('encrypted key', 'encrypted apk data')
 """
 header = SpkHeader.unpack(data)
 if header.magic != spkHeaderMagic:
  raise Exception('Wrong magic')
 keyHeaderOffset = SpkHeader.size + header.keyOffset
 keyHeader = SpkKeyHeader.unpack(data, keyHeaderOffset)
 keyOffset = keyHeaderOffset + SpkKeyHeader.size
 dataOffset = keyOffset + keyHeader.keySize
 return data[keyOffset:dataOffset], data[dataOffset:]

def dumpContainer(encryptedKey, encryptedData):
 """Builds an spk file from the encrypted key and data specified"""
 return SpkHeader.pack(magic=spkHeaderMagic, keyOffset=0) + SpkKeyHeader.pack(keySize=len(encryptedKey)) + encryptedKey + encryptedData

def decryptKey(encryptedKey):
 """Decrypts an RSA-encrypted key"""
 rsa = RSA.construct((constants.rsaModulus, constants.rsaExponent))
 try:
  return rsa.encrypt(encryptedKey, 0)[0]
 except NotImplementedError:
  # pycryptodome
  return long_to_bytes(rsa._encrypt(bytes_to_long(encryptedKey)))

def decryptData(key, encryptedData):
 """Decrypts the apk data using the specified AES key"""
 aes = AES.new(key, AES.MODE_ECB)
 return b''.join(util.unpad(aes.decrypt(c)) for c in util.chunk(encryptedData, constants.blockSize + constants.paddingSize))

def encryptData(key, data):
 """Encrypts the apk data using the specified AES key"""
 aes = AES.new(key, AES.MODE_ECB)
 return b''.join(aes.encrypt(util.pad(c, constants.paddingSize)) for c in util.chunk(data, constants.blockSize))
