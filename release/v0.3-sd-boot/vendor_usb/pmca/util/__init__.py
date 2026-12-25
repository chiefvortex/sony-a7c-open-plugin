"""Some utility functions to pack and unpack integers"""

import struct
from collections import namedtuple

def parse32le(data):
 return struct.unpack('<I', data)[0]

def dump32le(value):
 return struct.pack('<I', value)

def parse32be(data):
 return struct.unpack('>I', data)[0]

def dump32be(value):
 return struct.pack('>I', value)

def parse16le(data):
 return struct.unpack('<H', data)[0]

def dump16le(value):
 return struct.pack('<H', value)

def parse16be(data):
 return struct.unpack('>H', data)[0]

def dump16be(value):
 return struct.pack('>H', value)

def parse8(data):
 return struct.unpack('B', data)[0]

def dump8(value):
 return struct.pack('B', value)

class Struct(object):
 LITTLE_ENDIAN = '<'
 BIG_ENDIAN = '>'
 PADDING = '%dx'
 CHAR = 'c'
 STR = '%ds'
 INT64 = 'Q'
 INT32 = 'I'
 INT16 = 'H'
 INT8 = 'B'

 def __init__(self, name, fields, byteorder=LITTLE_ENDIAN):
  self.tuple = namedtuple(name, (n for n, fmt in fields if not isinstance(fmt, int)))
  self.format = byteorder + ''.join(self.PADDING % fmt if isinstance(fmt, int) else fmt for n, fmt in fields)
  self._struct = struct.Struct(self.format)
  self._unpack_from = self._struct.unpack_from
  self._pack = self._struct.pack
  self._make = self.tuple._make
  self.size = self._struct.size

 def unpack(self, data, offset = 0):
  if offset >= 0:
   try:
    return self._make(self._unpack_from(data, offset))
   except struct.error:
    return None
   except TypeError:
    data.seek(offset)
    data = data.read(self.size)
    if len(data) < self.size:
     return None
    return self._make(self._unpack_from(data))
  if isinstance(data, (bytes, bytearray, memoryview)):
   data = bytes(data)[offset:offset+self.size] if isinstance(data, memoryview) else data[offset:offset+self.size]
  else:
   data.seek(offset)
   data = data.read(self.size)
  if len(data) < self.size:
   return None
  return self._make(self._unpack_from(data))

 def pack(self, **kwargs):
  return self._pack(*self.tuple(**kwargs))
