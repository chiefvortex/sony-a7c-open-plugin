from . import *
from .setupapi import *
from .. import *

class VendorSpecificContext(BaseUsbContext):
 def __init__(self):
  super(VendorSpecificContext, self).__init__('Windows-vendor-specific', USB_CLASS_VENDOR_SPECIFIC)

 def listDevices(self, vendor):
  return _listDevices(vendor) if vendor is not None else (dev for dev in _listDevices() if dev.idVendor is None)

 def openDevice(self, device):
  return UnimplementedUsbDriver()

def _listDevices(vendor=None):
 vidTag = ('d_%04x&p' % vendor) if isinstance(vendor, int) and 0 <= vendor <= 0xffff else None
 for dev, (usbPath, _) in listDeviceClass(enumerator='USB', service=''):
  if vidTag and vidTag not in usbPath.lower():
   continue
  idVendor, idProduct = parseDeviceId(usbPath)
  if vendor is not None and idVendor != vendor:
   continue
  yield UsbDeviceHandle(None, idVendor, idProduct)

class UnimplementedUsbDriver(BaseUsbDriver):
 pass
