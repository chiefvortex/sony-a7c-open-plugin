import io
import time

from .transfer import *
from .. import *
from ....usb import *
from ....util import *

class UsbPlatformBackend(ShellPlatformBackend, FilePlatformBackend, MemoryPlatformBackend, BootloaderPlatformBackend, AndroidPlatformBackend, BackupPlatformBackend):
 USB_FEATURE_SHELL = 0x23
 USB_RESULT_ERROR = -1
 USB_RESULT_ERROR_PROTECTION = -2

 UsbShellRequest = Struct('UsbShellRequest', [
  ('cmd', Struct.STR % 4),
  ('data', Struct.STR % 0xfff8),
 ])

 UsbShellResponse = Struct('UsbShellResponse', [
  ('result', Struct.INT32),
 ])

 UsbMemoryReadRequest = Struct('UsbMemoryReadRequest', [
  ('offset', Struct.INT32),
  ('size', Struct.INT32),
 ])

 UsbBackupReadRequest = Struct('UsbBackupReadRequest', [
  ('id', Struct.INT32),
 ])

 UsbBackupWriteRequest = Struct('UsbBackupWriteRequest', [
  ('id', Struct.INT32),
  ('size', Struct.INT32),
  ('data', Struct.STR % 0xfff4),
 ])

 UsbBackupDataRequest = Struct('UsbBackupDataRequest', [
  ('size', Struct.INT32),
 ])

 UsbBackupProtectionRequest = Struct('UsbBackupProtectionRequest', [
  ('enable', Struct.INT32),
 ])

 UsbAndroidUnmountRequest = Struct('UsbAndroidUnmountRequest', [
  ('commitBackup', Struct.INT32),
 ])

 def __init__(self, dev):
  self.transfer = UsbSequenceTransfer(dev, self.USB_FEATURE_SHELL)
  self._initFastFrame()

 _U32 = struct.Struct('<I')
 _U32x2 = struct.Struct('<II')
 _ZEROS = memoryview(bytes(0xfff8))
 _BKWR_ERR = {USB_RESULT_ERROR_PROTECTION: 'Protection enabled'}

 def _initFastFrame(self):
  buf = bytearray(0x10000)
  mv = memoryview(buf)
  self._frameBuf = buf
  self._frameMv = mv
  self._payloadMv = mv[8:]
  self._dirty = 0

 def _sendFastFrame(self, tr, buf, errorStrings):
  seq = tr._sequence & 0xffffffff
  self._U32.pack_into(buf, 0, seq)
  d = tr._dev.sendSonyExtCommand(tr._cmd, buf, 8)
  if len(d) < 4:
   UsbSequenceTransferHeader.unpack(bytes(d[:4])).sequence
  if self._U32.unpack_from(d, 0)[0] != seq:
   raise Exception('Wrong sequence')
  tr._sequence = (seq + 1) & 0xffffffff
  if len(d) < 8:
   self.UsbShellResponse.unpack(bytes(d[4:])).result
  res = self._U32.unpack_from(d, 4)[0]
  if res & 0x80000000:
   raise Exception(errorStrings.get(res - 0x100000000, 'Unknown error'))
  return res

 def _fastReq(self, cmd, data=b'', errorStrings={}):
  tr = self.transfer
  if (
   type(tr) is UsbSequenceTransfer
   and 'send' not in tr.__dict__
   and isinstance(cmd, bytes)
   and len(cmd) == 4
   and isinstance(data, (bytes, bytearray, memoryview))
  ):
   if isinstance(data, memoryview) and (data.itemsize != 1 or data.ndim != 1):
    data = data.cast('B')
   n = len(data)
   if n <= 0xfff8:
    if getattr(self, '_frameBuf', None) is None:
     self._initFastFrame()
    self._frameMv[4:8] = cmd
    payload = self._payloadMv
    if n:
     payload[:n] = data
    dirty = self._dirty
    if n < dirty:
     payload[n:dirty] = self._ZEROS[:dirty - n]
    self._dirty = n
    return self._sendFastFrame(tr, self._frameBuf, errorStrings)
  if isinstance(data, (bytearray, memoryview)):
   data = bytes(data)
  r = self.UsbShellResponse.unpack(tr.send(self.UsbShellRequest.pack(
   cmd = cmd,
   data = data.ljust(0xfff8, b'\0'),
  ), self.UsbShellResponse.size))
  if r.result & 0x80000000:
   raise Exception(errorStrings.get(r.result - 0x100000000, 'Unknown error'))
  return r.result

 def _req(self, cmd, data=b'', errorStrings={}):
  tr = self.transfer
  if type(tr) is UsbSequenceTransfer and 'send' not in tr.__dict__ and isinstance(cmd, bytes) and len(cmd) == 4 and isinstance(data, (bytes, bytearray, memoryview)):
   return self._fastReq(cmd, data, errorStrings)
  if isinstance(data, (bytearray, memoryview)):
   data = bytes(data)
  r = self.UsbShellResponse.unpack(self.transfer.send(self.UsbShellRequest.pack(
   cmd = cmd,
   data = data.ljust(0xfff8, b'\0'),
  ), self.UsbShellResponse.size))
  if r.result & 0x80000000:
   raise Exception(errorStrings.get(r.result - 0x100000000, 'Unknown error'))
  return r.result

 def start(self):
  for i in range(10):
   try:
    self._req(b'TEST')
    break
   except (InvalidCommandException, UnknownMscException):
    pass
   time.sleep(.5)
  else:
   raise Exception('Shell not connected')

 def interactiveShell(self, conn):
  self._req(b'SHEL')
  usb_transfer_socket(self.transfer, conn)

 def writeFile(self, path, f):
  self._req(b'PUSH', path.encode('latin1'))
  usb_transfer_write(self.transfer, f)

 def readFile(self, path, f, sizeCb=None):
  size = self._req(b'PULL', path.encode('latin1'))
  if sizeCb:
   sizeCb(size)
  usb_transfer_read(self.transfer, f)

 def readMemory(self, offset, size, f):
  self._req(b'RMEM', self.UsbMemoryReadRequest.pack(offset=offset, size=size))
  usb_transfer_read(self.transfer, f)

 def readBootloader(self):
  for i in range(self._req(b'BLDR')):
   f = io.BytesIO()
   usb_transfer_read(self.transfer, f)
   yield f.getvalue()

 def readBackup(self, id):
  req = self._U32.pack(id) if isinstance(id, int) and not isinstance(id, bool) and 0 <= id <= 0xffffffff else self.UsbBackupReadRequest.pack(id=id)
  size = self._req(b'BKRD', req)
  tr = self.transfer
  if type(tr) is UsbSequenceTransfer and 'send' not in tr.__dict__:
   seq = tr._sequence & 0xffffffff
   d = tr._dev.sendSonyExtCommand(tr._cmd, self._U32.pack(seq), 4 + size)
   if len(d) < 4:
    UsbSequenceTransferHeader.unpack(bytes(d[:4])).sequence
   if self._U32.unpack_from(d, 0)[0] != seq:
    raise Exception('Wrong sequence')
   tr._sequence = (seq + 1) & 0xffffffff
   return d[4:]
  return tr.send(b'', size)

 def writeBackup(self, id, data):
  tr = self.transfer
  if (
   type(tr) is UsbSequenceTransfer
   and 'send' not in tr.__dict__
   and '_req' not in self.__dict__
   and type(self)._req is UsbPlatformBackend._req
   and isinstance(id, int)
   and not isinstance(id, bool)
   and 0 <= id <= 0xffffffff
   and isinstance(data, (bytes, bytearray, memoryview))
  ):
   mv = data.cast('B') if isinstance(data, memoryview) and (data.itemsize != 1 or data.ndim != 1) else data
   n = len(mv)
   if n <= 0xfff0:
    if getattr(self, '_frameBuf', None) is None:
     self._initFastFrame()
    buf = self._frameBuf
    self._frameMv[4:8] = b'BKWR'
    self._U32x2.pack_into(buf, 8, id, n)
    payload = self._payloadMv
    if n:
     payload[8:8 + n] = mv
    used = 8 + n
    dirty = self._dirty
    if used < dirty:
     payload[used:dirty] = self._ZEROS[:dirty - used]
    self._dirty = used
    self._sendFastFrame(tr, buf, self._BKWR_ERR)
    return
  if isinstance(data, (bytearray, memoryview)):
   data = bytes(data)
  self._req(b'BKWR', self.UsbBackupWriteRequest.pack(id=id, size=len(data), data=data.ljust(0xfff4, b'\0')), self._BKWR_ERR)

 def syncBackup(self):
  self._req(b'BKSY')

 def getBackupStatus(self):
  size = self._req(b'BKST')
  return self.transfer.send(b'', size)

 def getBackupData(self):
  self._req(b'BKDA')
  f = io.BytesIO()
  usb_transfer_read(self.transfer, f)
  return f.getvalue()

 def setBackupData(self, data):
  self._req(b'BKDW', self.UsbBackupDataRequest.pack(size=len(data)))
  usb_transfer_write(self.transfer, io.BytesIO(data))

 def setBackupProtection(self, enable):
  self._req(b'BKPR', self.UsbBackupProtectionRequest.pack(enable=enable))

 def mountAndroidData(self):
  size = self._req(b'AMNT')
  return self.transfer.send(b'', size).decode('latin1')

 def unmountAndroidData(self, commitBackup):
  self._req(b'AUMT', self.UsbAndroidUnmountRequest.pack(commitBackup=commitBackup))

 def stop(self):
  self._req(b'EXIT')
