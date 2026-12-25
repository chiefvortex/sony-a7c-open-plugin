import binascii
from collections import OrderedDict
import io

from .backend import *
from .backup import *

class Property(abc.ABC):
 def __init__(self, backend):
  self.backend = backend

 @abc.abstractmethod
 def get(self):
  pass


class BackupProperty(Property):
 def __init__(self, backend, name, backup=None):
  super(BackupProperty, self).__init__(backend)
  self._backup = backup if backup is not None else BackupInterface(BackupPlatformDataInterface(backend))
  self.name = name

 def _read(self):
  return self._backup.readProp(self.name)


class StrBackupProperty(BackupProperty):
 def get(self):
  return self._read().decode('latin1').rstrip('\0')


class HexBackupProperty(BackupProperty):
 def get(self):
  return binascii.hexlify(self._read()).decode('ascii').lstrip('0')


class BackupRegionProperty(Property):
 def __init__(self, backend, backup=None):
  super(BackupRegionProperty, self).__init__(backend)
  self._backup = backup if backup is not None else BackupInterface(BackupPlatformDataInterface(backend))

 def get(self):
  return self._backup.getRegion()


class FirmwareVersionProperty(Property):
 def get(self):
  f = io.BytesIO()
  self.backend.readFile('/setting/updater/dat4', f)
  data = f.getvalue()
  if len(data) != 2:
   raise Exception('Wrong version file size')
  return '%x.%02x' % (ord(data[1:]), ord(data[:1]))


class PropertyInterface:
 def __init__(self, backend):
  self.backend = backend
  self._props = OrderedDict()
  isBackup = isinstance(backend, BackupPlatformBackend)
  self._backup = BackupInterface(BackupPlatformDataInterface(backend)) if isBackup else None

  if isBackup:
   self.addProp('modelName', 'Model', StrBackupProperty(backend, 'modelName', self._backup))
   self.addProp('modelCode', 'Product code', HexBackupProperty(backend, 'modelCode', self._backup))
   self.addProp('serialNumber', 'Serial number', HexBackupProperty(backend, 'serialNumber', self._backup))
   self.addProp('backupRegion', 'Backup region', BackupRegionProperty(backend, self._backup))
  if isinstance(backend, FilePlatformBackend):
   self.addProp('firmwareVersion', 'Firmware version', FirmwareVersionProperty(backend))
  if isBackup:
   self.addProp('androidPlatformVersion', 'Android platform version', StrBackupProperty(backend, 'androidPlatformVersion', self._backup))

 def addProp(self, name, desc, prop):
  self._props[name] = (desc, prop)

 def getProp(self, name):
  return self._props[name][1].get()

 def getProps(self):
  for name, (desc, prop) in self._props.items():
   try:
    yield name, desc, prop.get()
   except:
    pass
