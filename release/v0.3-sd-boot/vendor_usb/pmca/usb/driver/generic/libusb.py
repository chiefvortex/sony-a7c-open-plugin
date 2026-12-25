"""A wrapper to use libusb. Default on linux, on Windows you have to install a generic driver for your camera"""

import usb.core
import usb.util

from . import *

from array import array as _byte_array
import ctypes.util
from weakref import WeakKeyDictionary

_backendCache = (None, None)
_ifaceCache = WeakKeyDictionary()


class _DetachedDescriptor(object):
 def __init__(self, src, items=None):
  for k, v in getattr(src, '__dict__', {}).items():
   if v is None or isinstance(v, (int, float, str, bytes, bytearray)):
    setattr(self, k, v)
  for k in ('bInterfaceNumber', 'bAlternateSetting', 'bNumEndpoints', 'bInterfaceClass', 'bInterfaceSubClass', 'bInterfaceProtocol', 'iInterface', 'bLength', 'bDescriptorType', 'bEndpointAddress', 'bmAttributes', 'wMaxPacketSize', 'bInterval', 'bRefresh', 'bSynchAddress', 'extra_descriptors'):
   if not hasattr(self, k) and hasattr(src, k):
    v = getattr(src, k)
    if v is None or isinstance(v, (int, float, str, bytes, bytearray)):
     setattr(self, k, v)
    elif k == 'extra_descriptors':
     setattr(self, k, bytes(v))
  self._items = items

 def __iter__(self):
  return iter(self._items)

 def __len__(self):
  return len(self._items)

 def __getitem__(self, idx):
  return self._items[idx]


def _cacheInterface(dev, iface):
 if iface is not None:
  cached = iface
  if getattr(iface, 'device', None) is dev or getattr(getattr(iface, 'configuration', None), 'device', None) is dev:
   cached = _DetachedDescriptor(iface, tuple(_DetachedDescriptor(ep) for ep in iface))
  try:
   _ifaceCache[dev] = cached
  except TypeError:
   pass
 return iface


def _getPrimaryInterface(dev):
 if getattr(dev, 'bNumConfigurations', None) == 1:
  try:
   iface = _ifaceCache.get(dev)
  except TypeError:
   iface = None
  if iface is not None:
   return iface
  try:
   iface = dev[0][(0, 0)]
  except (TypeError, KeyError, IndexError, ValueError):
   iface = next((interface for config in dev for interface in config), None)
  else:
   if iface is None:
    iface = next((interface for config in dev for interface in config), None)
  return _cacheInterface(dev, iface)
 return next((interface for config in dev for interface in config), None)


def _resolveBackend():
 global _backendCache
 findLib = ctypes.util.find_library
 cachedFindLib, backend = _backendCache
 if backend is not None and cachedFindLib is findLib:
  return backend
 backend = None
 try:
  import usb.backend.libusb1 as _libusb1
  backend = _libusb1.get_backend()
 except Exception:
  _libusb1 = None
 if backend is None and _libusb1 is not None:
  try:
   import libusb_package as _libusb_pkg
   pkgFind = getattr(_libusb_pkg, 'find_library', None)
   if pkgFind is not None:
    backend = _libusb1.get_backend(find_library=pkgFind)
  except Exception:
   pass
 if backend is None:
  try:
   import usb.backend.libusb0 as _libusb0
   backend = _libusb0.get_backend()
  except Exception:
   pass
 if backend is not None:
  _backendCache = (findLib, backend)
 return backend

class _UsbContext(BaseUsbContext):
 def __init__(self, name, classType, driverClass):
  super(_UsbContext, self).__init__('libusb-%s' % name, classType)
  self._driverClass = driverClass

 def listDevices(self, vendor):
  return _listDevices(vendor, self.classType)

 def openDevice(self, device):
  return self._driverClass(UsbBackend(device.handle))


class MscContext(_UsbContext):
 def __init__(self):
  super(MscContext, self).__init__('MSC', USB_CLASS_MSC, None)

 def openDevice(self, device):
  backend = UsbBackend(device.handle)
  interface = _getPrimaryInterface(device.handle)
  if interface.bInterfaceProtocol in (0, 1):
   return MscCbiDriver(backend)
  elif interface.bInterfaceProtocol == 0x50:
   return MscBbbDriver(backend)
  else:
   raise Exception('Invalid protocol')

class MtpContext(_UsbContext):
 def __init__(self):
  super(MtpContext, self).__init__('MTP', USB_CLASS_PTP, MtpDriver)

class VendorSpecificContext(_UsbContext):
 def __init__(self):
  super(VendorSpecificContext, self).__init__('vendor-specific', USB_CLASS_VENDOR_SPECIFIC, GenericUsbDriver)


def _listDevices(vendor, classType):
 """Lists all detected USB devices"""
 backend = _resolveBackend() if getattr(usb.core.find, '__module__', None) == 'usb.core' else None
 devs = usb.core.find(find_all=True, idVendor=vendor, backend=backend) if backend is not None else usb.core.find(find_all=True, idVendor=vendor)
 for dev in devs:
  interface = _getPrimaryInterface(dev)
  if interface and interface.bInterfaceClass == classType:
   yield UsbDeviceHandle(dev, dev.idVendor, dev.idProduct)


class UsbBackend(BaseUsbBackend):
 """Bulk reading and writing to USB devices"""

 def __init__(self, device):
  self.dev = device
  self.dev.default_timeout = 5000

 def __del__(self):
  usb.util.dispose_resources(self.dev)

 def getId(self):
  return self.dev.idVendor, self.dev.idProduct

 def getEndpoints(self):
  if getattr(self.dev, 'bNumConfigurations', None) == 1:
   try:
    iface = _ifaceCache.get(self.dev)
   except TypeError:
    iface = None
   if iface is not None and getattr(iface, 'bInterfaceNumber', 0) == 0 and getattr(iface, 'bAlternateSetting', 0) == 0:
    return iface
   try:
    iface = self.dev[0][(0, 0)]
   except (TypeError, KeyError, IndexError):
    iface = self.dev.get_active_configuration()[(0, 0)]
   return _cacheInterface(self.dev, iface)
  return self.dev.get_active_configuration()[(0, 0)]

 def reset(self):
  try:
   if self.dev.is_kernel_driver_active(0):
    self.dev.detach_kernel_driver(0)
  except NotImplementedError:
   pass

 def clearHalt(self, ep):
  self.dev.clear_halt(ep)

 def read(self, ep, length, timeout=None):
  try:
   return self.dev.read(ep, length, timeout).tobytes()
  except usb.core.USBError:
   raise GenericUsbException()

 def write(self, ep, data):
  if isinstance(data, (bytes, bytearray, memoryview)) and getattr(type(self.dev), '__module__', None) == 'usb.core':
   buf = _byte_array('B')
   try:
    buf.frombytes(data)
   except BufferError:
    buf.frombytes(data.tobytes())
   data = buf
  try:
   self.dev.write(ep, data)
  except usb.core.USBError:
   raise GenericUsbException()

 def classInterfaceRequestOut(self, request, value, index, data=b''):
  try:
   self.dev.ctrl_transfer(usb.util.CTRL_OUT | usb.util.CTRL_TYPE_CLASS | usb.util.CTRL_RECIPIENT_INTERFACE, request, value, index, data)
  except usb.core.USBError as e:
   raise GenericUsbException()

 def vendorRequestOut(self, request, value, index, data=b''):
  try:
   self.dev.ctrl_transfer(usb.util.CTRL_OUT | usb.util.CTRL_TYPE_VENDOR | usb.util.CTRL_RECIPIENT_OTHER, request, value, index, data)
  except usb.core.USBError as e:
   raise GenericUsbException()
