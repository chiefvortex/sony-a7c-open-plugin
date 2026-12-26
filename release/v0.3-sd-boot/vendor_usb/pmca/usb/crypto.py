# Source: https://github.com/ajalt/python-sha1
import struct

def _left_rotate(n, b):
 return ((n << b) | (n >> (32 - b))) & 0xffffffff

def sha1(message, length=-1):
 if length < 0:
  length = len(message)
 h0 = 0x67452301
 h1 = 0xEFCDAB89
 h2 = 0x98BADCFE
 h3 = 0x10325476
 h4 = 0xC3D2E1F0
 message += b'\x80'
 if type(message) is not bytes:
  message = memoryview(message).tobytes()
 padded = message + _PAD_ZEROS[len(message) & 63] + _PACK_U64(length * 8)
 return _compress_blocks(padded)


import ctypes
import ctypes.util
import hashlib
import os
import sys

_PACK_U64 = struct.Struct('>Q').pack
_UNPACK_16I = struct.Struct('>16I').unpack_from
_PACK_BE5I = struct.Struct('>5I').pack
_UNPACK_LE5I = struct.Struct('<5I').unpack_from
_PAD_ZEROS = tuple(b'\x00' * ((56 - r) % 64) for r in range(64))
_FAULTY_TRAILERS = tuple(
 b'\x80' + (b'\x00' * ((55 - r) & 63)) + _PACK_U64((r & 0x1f) * 8)
 for r in range(64)
)
_sha1_stdlib = hashlib.sha1
_create_ctx = ctypes.create_string_buffer
_SELFTEST_PADDED = (b'A' * 64) + _FAULTY_TRAILERS[0]
_SELFTEST_DIGEST = b'\x04\xdc\x65\x01\x39\x0b\x6d\x77\x01\x7d\xc2\xb2\x8f\x31\xaa\x7a\xf0\xf9\x79\x30'


def _py_compress_blocks(padded):
 h0 = 0x67452301
 h1 = 0xEFCDAB89
 h2 = 0x98BADCFE
 h3 = 0x10325476
 h4 = 0xC3D2E1F0
 w = [0] * 80
 unpack16 = _UNPACK_16I
 for off in range(0, len(padded), 64):
  w[:16] = unpack16(padded, off)
  for j in range(16, 80):
   t = w[j - 3] ^ w[j - 8] ^ w[j - 14] ^ w[j - 16]
   w[j] = ((t << 1) | (t >> 31)) & 0xffffffff
  a, b, c, d, e = h0, h1, h2, h3, h4
  for j in range(20):
   a, b, c, d, e = (((a << 5) | (a >> 27)) + (d ^ (b & (c ^ d))) + e + 0x5A827999 + w[j]) & 0xffffffff, a, ((b << 30) | (b >> 2)) & 0xffffffff, c, d
  for j in range(20, 40):
   a, b, c, d, e = (((a << 5) | (a >> 27)) + (b ^ c ^ d) + e + 0x6ED9EBA1 + w[j]) & 0xffffffff, a, ((b << 30) | (b >> 2)) & 0xffffffff, c, d
  for j in range(40, 60):
   a, b, c, d, e = (((a << 5) | (a >> 27)) + ((b & c) | (b & d) | (c & d)) + e + 0x8F1BBCDC + w[j]) & 0xffffffff, a, ((b << 30) | (b >> 2)) & 0xffffffff, c, d
  for j in range(60, 80):
   a, b, c, d, e = (((a << 5) | (a >> 27)) + (b ^ c ^ d) + e + 0xCA62C1D6 + w[j]) & 0xffffffff, a, ((b << 30) | (b >> 2)) & 0xffffffff, c, d
  h0 = (h0 + a) & 0xffffffff
  h1 = (h1 + b) & 0xffffffff
  h2 = (h2 + c) & 0xffffffff
  h3 = (h3 + d) & 0xffffffff
  h4 = (h4 + e) & 0xffffffff
 return _PACK_BE5I(h0, h1, h2, h3, h4)


def _make_c_compressor(lib, init_name, update_name, len_ctype):
 init_fn = getattr(lib, init_name, None)
 update_fn = getattr(lib, update_name, None)
 if init_fn is None or update_fn is None:
  return None
 init_fn.argtypes = (ctypes.c_void_p,)
 init_fn.restype = ctypes.c_int
 update_fn.argtypes = (ctypes.c_void_p, ctypes.c_char_p, len_ctype)
 update_fn.restype = ctypes.c_int

 def _c_compress_blocks(padded, _strict=False):
  ctx = _create_ctx(128)
  if init_fn(ctx) != 1:
   if _strict:
    raise RuntimeError('SHA1_Init failed')
   return _py_compress_blocks(padded)
  n = len(padded)
  if n <= 0x40000000:
   if update_fn(ctx, padded, n) != 1:
    if _strict:
     raise RuntimeError('SHA1_Update failed')
    return _py_compress_blocks(padded)
  else:
   mv = memoryview(padded)
   for off in range(0, n, 0x40000000):
    chunk = mv[off:off + 0x40000000].tobytes()
    if update_fn(ctx, chunk, len(chunk)) != 1:
     if _strict:
      raise RuntimeError('SHA1_Update failed')
     return _py_compress_blocks(padded)
  return _PACK_BE5I(*_UNPACK_LE5I(ctx, 0))

 return _c_compress_blocks


def _iter_c_candidates(find_lib, platform):
 if platform == 'darwin':
  yield ('/usr/lib/libSystem.B.dylib', 'CC_SHA1_Init', 'CC_SHA1_Update', ctypes.c_uint32)
  yield ('libSystem.B.dylib', 'CC_SHA1_Init', 'CC_SHA1_Update', ctypes.c_uint32)
  yield (None, 'CC_SHA1_Init', 'CC_SHA1_Update', ctypes.c_uint32)
  yield (None, 'SHA1_Init', 'SHA1_Update', ctypes.c_size_t)
  direct_names = ('libcrypto.dylib',)
 elif platform == 'win32':
  direct_names = ()
 else:
  yield (None, 'SHA1_Init', 'SHA1_Update', ctypes.c_size_t)
  direct_names = ('libcrypto.so.3', 'libcrypto.so.1.1', 'libcrypto.so.1.0.0', 'libcrypto.so')

 seen = set()
 if platform == 'win32':
  try:
   import _hashlib as _hl
   dll_dir = os.path.dirname(getattr(_hl, '__file__', '') or '')
   if dll_dir and os.path.isdir(dll_dir):
    for entry in sorted(os.listdir(dll_dir)):
     low = entry.lower()
     if low.startswith('libcrypto') and low.endswith('.dll'):
      full = os.path.join(dll_dir, entry)
      seen.add(full)
      yield (full, 'SHA1_Init', 'SHA1_Update', ctypes.c_size_t)
  except Exception:
   pass
  for name in ('libcrypto-3-x64.dll', 'libcrypto-3.dll', 'libcrypto-1_1-x64.dll', 'libcrypto-1_1.dll', 'libeay32.dll'):
   seen.add(name)
   yield (name, 'SHA1_Init', 'SHA1_Update', ctypes.c_size_t)

 for name in direct_names:
  seen.add(name)
  yield (name, 'SHA1_Init', 'SHA1_Update', ctypes.c_size_t)

 for probe in ('crypto', 'libcrypto', 'eay32', 'libeay32'):
  try:
   found = find_lib(probe)
  except Exception:
   found = None
  if found and found not in seen:
   seen.add(found)
   yield (found, 'SHA1_Init', 'SHA1_Update', ctypes.c_size_t)


def _init_compressor(cdll_loader=None, find_lib=None, platform=None):
 if cdll_loader is None:
  cdll_loader = ctypes.CDLL
 if find_lib is None:
  find_lib = ctypes.util.find_library
 if platform is None:
  platform = sys.platform
 for lib_spec, init_sym, upd_sym, len_ctype in _iter_c_candidates(find_lib, platform):
  try:
   lib = cdll_loader(lib_spec)
   fn = _make_c_compressor(lib, init_sym, upd_sym, len_ctype)
   if fn is not None:
    res = fn(_SELFTEST_PADDED, True)
    if type(res) is bytes and len(res) == 20 and res == _SELFTEST_DIGEST:
     return fn, '%s:%s' % (lib_spec or 'process', init_sym)
  except Exception:
   continue
 return _py_compress_blocks, 'python'


_compress_blocks, _COMPRESS_BACKEND = _init_compressor()


def sha1_faulty(message):
 # The sha1 implementation in Sony's senser component has a small bug which is replicated here.
 if type(message) is not bytes:
  message = memoryview(message).tobytes()
 n = len(message)
 if n < 32:
  return _sha1_stdlib(message).digest()
 return _compress_blocks(message + _FAULTY_TRAILERS[n & 63])
