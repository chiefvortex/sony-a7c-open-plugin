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

def parse(data):
 """Parses an spk file

 Returns:
  The contained apk data
 """
 encryptedKey, encryptedData = parseContainer(data)
 key = decryptKey(encryptedKey)
 return decryptData(key, encryptedData)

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
 mv = memoryview(data)
 if mv.itemsize != 1:
  mv = mv.cast('B')
 total = len(mv)
 if total == 0:
  return b''
 blockSize = constants.blockSize
 padSize = constants.paddingSize
 if padSize != 16 or blockSize <= 0 or (blockSize & 15):
  return b''.join(aes.encrypt(util.pad(bytes(mv[i:i + blockSize]), padSize)) for i in range(0, total, blockSize))
 if total <= blockSize and total <= 65536:
  tailPad = 16 - (total & 15)
  return aes.encrypt(bytes(mv) + bytes([tailPad]) * tailPad)
 fullChunks, rem = divmod(total, blockSize)
 tailPad = 16 - (rem & 15) if rem else 0
 out = bytearray(fullChunks * (blockSize + 16) + rem + tailPad)
 outMv = memoryview(out)
 encFullPad = aes.encrypt(b'\x10' * 16) if (fullChunks or tailPad == 16) else b''
 pos = 0
 dst = 0
 useOutput = True
 for _ in range(fullChunks):
  chunkMv = mv[pos:pos + blockSize]
  if useOutput:
   try:
    aes.encrypt(chunkMv, output=outMv[dst:dst + blockSize])
   except TypeError:
    useOutput = False
  if not useOutput:
   try:
    out[dst:dst + blockSize] = aes.encrypt(chunkMv)
   except TypeError:
    out[dst:dst + blockSize] = aes.encrypt(bytes(chunkMv))
  dst += blockSize
  out[dst:dst + 16] = encFullPad
  dst += 16
  pos += blockSize
 if rem:
  aligned = rem - (rem & 15)
  if aligned:
   chunkMv = mv[pos:pos + aligned]
   if useOutput:
    try:
     aes.encrypt(chunkMv, output=outMv[dst:dst + aligned])
    except TypeError:
     useOutput = False
   if not useOutput:
    try:
     out[dst:dst + aligned] = aes.encrypt(chunkMv)
    except TypeError:
     out[dst:dst + aligned] = aes.encrypt(bytes(chunkMv))
   dst += aligned
   pos += aligned
  if tailPad == 16:
   out[dst:dst + 16] = encFullPad
  else:
   lastBlk = bytes(mv[pos:total]) + bytes([tailPad]) * tailPad
   if useOutput:
    try:
     aes.encrypt(lastBlk, output=outMv[dst:dst + 16])
    except TypeError:
     useOutput = False
   if not useOutput:
    out[dst:dst + 16] = aes.encrypt(lastBlk)
 outMv.release()
 return bytes(out)
