import abc
from collections import namedtuple

from .driver import *
from ..util import *

MscDeviceInfo = namedtuple('MscDeviceInfo', 'manufacturer, model')
MtpDeviceInfo = namedtuple('MtpDeviceInfo', 'manufacturer, model, serialNumber, operationsSupported, vendorExtension')

class MscException(Exception):
 pass

class UnknownMscException(MscException):
 pass

class MtpException(Exception):
 pass

class InvalidCommandException(Exception):
 pass


class UsbDevice(object):
 def __init__(self, driver):
  self.driver = driver
  self.reset()

 def reset(self):
  self.driver.reset()


class MscDevice(UsbDevice):
 """Manages communication with a USB mass storage device"""
 MSC_OC_INQUIRY = 0x12

 MSC_SENSE_InvalidCommandOperationCode = (0x5, 0x20, 0x0)

 def _checkResponse(self, sense):
  if sense != MSC_SENSE_OK:
   msg = 'Mass storage error: Sense 0x%x 0x%x 0x%x' % sense
   if sense == self.MSC_SENSE_InvalidCommandOperationCode:
    raise InvalidCommandException(msg)
   elif sense == MSC_SENSE_ERROR_UNKNOWN:
    raise UnknownMscException(msg)
   else:
    raise MscException(msg)

 def reset(self):
  super(MscDevice, self).reset()
  self.driver.sendCommand(6 * b'\0')

 def _sendInquiryCommand(self, size):
  response, data = self.driver.sendReadCommand(dump8(self.MSC_OC_INQUIRY) + 3*b'\0' + dump8(size) + b'\0', size)
  self._checkResponse(response)
  return data

 def getDeviceInfo(self):
  """SCSI Inquiry command"""
  l = 5 + parse8(self._sendInquiryCommand(5)[4:5])
  data = self._sendInquiryCommand(l)

  vendor = data[8:16].decode('latin1').rstrip(' \0')
  product = data[16:32].decode('latin1').rstrip(' \0')
  return MscDeviceInfo(vendor, product)


class MtpDevice(UsbDevice):
 """Manages communication with a PTP/MTP device. Inspired by libptp2"""
 PTP_OC_GetDeviceInfo = 0x1001
 PTP_OC_OpenSession = 0x1002
 PTP_OC_CloseSession = 0x1003
 PTP_RC_OK = 0x2001
 PTP_RC_SessionNotOpen = 0x2003
 PTP_RC_ParameterNotSupported = 0x2006
 PTP_RC_DeviceBusy = 0x2019
 PTP_RC_SessionAlreadyOpened = 0x201E

 def __init__(self, driver):
  super(MtpDevice, self).__init__(driver)
  self.openSession()

 def _checkResponse(self, code, acceptedCodes=[]):
  if code not in [self.PTP_RC_OK] + acceptedCodes:
   msg = 'MTP error 0x%x' % code
   if code == self.PTP_RC_ParameterNotSupported:
    raise InvalidCommandException(msg)
   else:
    raise MtpException(msg)

 def _parseString(self, data, offset):
  length = parse8(data[offset:offset+1])
  offset += 1
  end = offset + 2*length
  return end, data[offset:end].decode('utf16')[:-1]

 def _parseIntArray(self, data, offset):
  length = parse32le(data[offset:offset+4])
  offset += 4
  end = offset + 2*length
  return end, [parse16le(data[o:o+2]) for o in range(offset, end, 2)]

 def _parseDeviceInfo(self, data):
  offset = 8
  offset, vendorExtension = self._parseString(data, offset)
  offset += 2

  try:
   _u32, _uf, _u16dec = MtpDevice._DI_FAST
  except AttributeError:
   import codecs
   _u32, _uf, _u16dec = MtpDevice._DI_FAST = (struct.Struct('<I').unpack_from, struct.unpack_from, codecs.utf_16_le_decode)

  nOps = _u32(data, offset)[0]
  offset += 4
  if nOps:
   operationsSupported = set(_uf('<%dH' % nOps, data, offset))
   offset += 2 * nOps
  else:
   operationsSupported = set()

  n = len(data)
  for _ in (0, 1, 2, 3):
   offset += 4 + 2 * _u32(data, offset)[0]
   if offset > n:
    raise struct.error('truncated MTP int array')

  if offset < n and offset + 1 + 2 * data[offset] <= n:
   l = data[offset]
   end = offset + 1 + 2 * l
   manufacturer = _u16dec(data[offset + 1:end], 'strict', True)[0][:-1] if l else ''
   offset = end
  else:
   offset, manufacturer = self._parseString(data, offset)

  if offset < n and offset + 1 + 2 * data[offset] <= n:
   l = data[offset]
   end = offset + 1 + 2 * l
   model = _u16dec(data[offset + 1:end], 'strict', True)[0][:-1] if l else ''
   offset = end
  else:
   offset, model = self._parseString(data, offset)

  if offset < n and offset + 1 + 2 * data[offset] <= n:
   offset += 1 + 2 * data[offset]
  else:
   offset, _ = self._parseString(data, offset)

  if offset < n and offset + 1 + 2 * data[offset] <= n:
   l = data[offset]
   end = offset + 1 + 2 * l
   serial = _u16dec(data[offset + 1:end], 'strict', True)[0][:-1] if l else ''
   offset = end
  else:
   offset, serial = self._parseString(data, offset)

  return MtpDeviceInfo(manufacturer, model, serial, operationsSupported, vendorExtension)

 def openSession(self, id=1):
  """Opens a new MTP session"""
  response = self.driver.sendCommand(self.PTP_OC_OpenSession, [id])
  self._checkResponse(response, [self.PTP_RC_SessionAlreadyOpened])

 def closeSession(self):
  """Closes the current session"""
  response = self.driver.sendCommand(self.PTP_OC_CloseSession, [])
  self._checkResponse(response, [self.PTP_RC_SessionNotOpen])

 def getDeviceInfo(self):
  """Gets and parses device information"""
  response, data = self.driver.sendReadCommand(self.PTP_OC_GetDeviceInfo, [])
  self._checkResponse(response)
  return self._parseDeviceInfo(data)
