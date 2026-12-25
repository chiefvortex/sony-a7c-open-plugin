import select
import signal
import threading

from ....util import *

UsbSequenceTransferHeader = Struct('UsbSequenceTransferHeader', [
 ('sequence', Struct.INT32),
])

_U32 = struct.Struct('<I')
_U32x2 = struct.Struct('<II')
_U32x3 = struct.Struct('<III')
_U32x4 = struct.Struct('<IIII')

class UsbSequenceTransfer(object):
 def __init__(self, dev, cmd):
  self._dev = dev
  self._cmd = cmd
  self._sequence = 0

 def send(self, data, bufferSize):
  seq = self._sequence
  payload = _U32.pack(seq) + (bytes(data) if isinstance(data, memoryview) else data)
  d = self._dev.sendSonyExtCommand(self._cmd, payload, 4 + bufferSize)
  if len(d) < 4:
   UsbSequenceTransferHeader.unpack(d[:4]).sequence
  if _U32.unpack_from(d, 0)[0] != seq:
   raise Exception("Wrong sequence")
  self._sequence = seq + 1
  return d[4:]

 def _sendRaw(self, frame, bufferSize):
  seq = self._sequence
  d = self._dev.sendSonyExtCommand(self._cmd, frame, 4 + bufferSize)
  if len(d) < 4:
   UsbSequenceTransferHeader.unpack(d[:4]).sequence
  if _U32.unpack_from(d, 0)[0] != seq:
   raise Exception("Wrong sequence")
  self._sequence = seq + 1
  return d


USB_STATUS_EOF = 1
USB_STATUS_CANCEL = 1

UsbStatusMsg = Struct('UsbStatusMsg', [
 ('status', Struct.INT32),
])

UsbDataMsg = Struct('UsbDataMsg', [
 ('size', Struct.INT32),
 ('data', Struct.STR % 0xfff8),
])

UsbSocketHeader = Struct('UsbSocketHeader', [
 ('status', Struct.INT32),
 ('rxSize', Struct.INT32),
 ('txSize', Struct.INT32),
])

USB_SOCKET_BUFFER_SIZE = 0xfff4


def usb_transfer_socket(transfer, conn):
 interruptible = threading.current_thread() is threading.main_thread()
 closed = threading.Event()
 if not conn:
  closed.set()

 if interruptible:
  def sigHandler(sig, frame):
   if not closed.isSet():
    print("Aborting...")
    conn.close()
    closed.set()
  oldHandler = signal.signal(signal.SIGINT, sigHandler)

 rxBuf = b''
 txBuf = b''
 while True:
  ready = select.select([conn], [conn], [], 0) if not closed.isSet() else ([], [], [])

  # Write to socket
  if not closed.isSet() and rxBuf != b'' and ready[1]:
   try:
    n = conn.send(rxBuf)
    rxBuf = rxBuf[n:]
   except ConnectionError:
    conn.close()
    closed.set()
  if closed.isSet():
   rxBuf = b''

  # Read from socket
  if not closed.isSet() and txBuf == b'' and ready[0]:
   try:
    txBuf = conn.recv(USB_SOCKET_BUFFER_SIZE)
    if txBuf == b'':
     raise ConnectionError()
   except ConnectionError:
    conn.close()
    closed.set()

  # Send & receive headers
  masterHeader = UsbSocketHeader.tuple(
   USB_STATUS_EOF if closed.isSet() else 0,
   USB_SOCKET_BUFFER_SIZE if rxBuf == b'' else 0,
   len(txBuf),
  )
  if isinstance(transfer, UsbSequenceTransfer) and type(transfer).send is UsbSequenceTransfer.send and 'send' not in transfer.__dict__:
   rawHeader = transfer._sendRaw(_U32x4.pack(transfer._sequence, *masterHeader), 12)
   slaveHeader = UsbSocketHeader.tuple._make(_U32x3.unpack_from(rawHeader, 4)) if len(rawHeader) >= 16 else None
  else:
   rawHeader = transfer.send(_U32x3.pack(*masterHeader), 12)
   slaveHeader = UsbSocketHeader.tuple._make(_U32x3.unpack_from(rawHeader, 0)) if len(rawHeader) >= 12 else None

  # Calculate transfer size
  rxSize = min(masterHeader.rxSize, slaveHeader.txSize)
  txSize = min(masterHeader.txSize, slaveHeader.rxSize)

  # End condition
  if masterHeader.status == USB_STATUS_EOF and slaveHeader.status == USB_STATUS_EOF:
   break

  # Close socket if requested
  if not closed.isSet() and rxBuf == b'' and slaveHeader.status == USB_STATUS_EOF:
   conn.close()
   closed.set()

  # Send & receive data
  data = transfer.send(txBuf[:txSize], rxSize)
  txBuf = txBuf[txSize:]
  if rxSize > 0:
   rxBuf = data

 if interruptible:
  signal.signal(signal.SIGINT, oldHandler)


def usb_transfer_read(transfer, f, total=0, progress=None):
 interruptible = threading.current_thread() is threading.main_thread()
 abortFlag = threading.Event()

 if interruptible:
  def sigHandler(sig, frame):
   if not abortFlag.isSet():
    print("Aborting...")
    abortFlag.set()
  oldHandler = signal.signal(signal.SIGINT, sigHandler)

 written = 0
 useRaw = isinstance(transfer, UsbSequenceTransfer) and type(transfer).send is UsbSequenceTransfer.send and 'send' not in transfer.__dict__
 while True:
  statusVal = USB_STATUS_CANCEL if abortFlag.isSet() else 0
  if useRaw:
   raw = transfer._sendRaw(_U32x2.pack(transfer._sequence, statusVal), 0xfffc)
   if len(raw) < 0x10000:
    UsbDataMsg.unpack(raw[4:]).data
   size = _U32.unpack_from(raw, 4)[0]
   f.write(memoryview(raw)[8:8 + (size if size <= 0xfff8 else 0xfff8)])
  else:
   resp = transfer.send(_U32.pack(statusVal), 0xfffc)
   if len(resp) < 0xfffc:
    UsbDataMsg.unpack(resp).data
   size = _U32.unpack_from(resp, 0)[0]
   f.write(memoryview(resp)[4:4 + (size if size <= 0xfff8 else 0xfff8)])
  written += size
  if progress:
   progress(written, total)
  if size == 0 or statusVal == USB_STATUS_CANCEL:
   break

 if interruptible:
  signal.signal(signal.SIGINT, oldHandler)


def usb_transfer_write(transfer, f, total=0, progress=None):
 interruptible = threading.current_thread() is threading.main_thread()
 flag = threading.Event()

 if interruptible:
  def sigHandler(sig, frame):
   if not flag.isSet():
    print("Aborting...")
    flag.set()
  oldHandler = signal.signal(signal.SIGINT, sigHandler)

 written = 0
 useRaw = isinstance(transfer, UsbSequenceTransfer) and type(transfer).send is UsbSequenceTransfer.send and 'send' not in transfer.__dict__
 buf = bytearray(0x10000)
 mv = memoryview(buf)
 payloadView = mv[8:]
 readinto = getattr(f, 'readinto', None)
 dirty = 0
 while True:
  if flag.isSet():
   n = 0
  elif readinto is not None:
   try:
    n = readinto(payloadView) or 0
   except (TypeError, ValueError, NotImplementedError, AttributeError):
    readinto = None
    data = f.read(0xfff8)
    n = len(data)
    if n:
     payloadView[:n] = data
  else:
   data = f.read(0xfff8)
   n = len(data)
   if n:
    payloadView[:n] = data
  if n < dirty:
   payloadView[n:dirty] = b'\0' * (dirty - n)
  dirty = n
  if useRaw:
   _U32x2.pack_into(buf, 0, transfer._sequence, n)
   raw = transfer._sendRaw(buf, 4)
   if len(raw) < 8:
    UsbStatusMsg.unpack(raw[4:]).status
   statusVal = _U32.unpack_from(raw, 4)[0]
  else:
   _U32.pack_into(buf, 4, n)
   resp = transfer.send(bytes(mv[4:]), 4)
   if len(resp) < 4:
    UsbStatusMsg.unpack(resp).status
   statusVal = _U32.unpack_from(resp, 0)[0]
  written += n
  if progress:
   progress(written, total)
  if n == 0 or statusVal == USB_STATUS_CANCEL:
   break

 if interruptible:
  signal.signal(signal.SIGINT, oldHandler)
