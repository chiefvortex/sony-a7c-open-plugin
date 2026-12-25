import abc

from .backend import *
from .backup import *
from ..util import *

class BaseTweak(abc.ABC):
 def available(self):
  try:
   self.enabled()
   return True
  except:
   return False

 @abc.abstractmethod
 def enabled(self):
  pass

 @abc.abstractmethod
 def setEnabled(self, enabled):
  pass

 def strValue(self):
  return 'Enabled' if self.enabled() else 'Disabled'


class BackupTweak(BaseTweak):
 def __init__(self, backup, name, checkValue):
  self._backup = backup
  self._name = name
  self._checkValue = checkValue

 def read(self):
  return self._backup.readProp(self._name)

 def available(self):
  try:
   data = self.read()
   if self._checkValue:
    return data == self.onValue() or data == self.offValue()
   else:
    return True
  except:
   return False

 def enabled(self):
  return self.read() == self.onValue()

 def setEnabled(self, enabled):
  self._backup.writeProp(self._name, self.onValue() if enabled else self.offValue())

 @abc.abstractmethod
 def offValue(self):
  pass

 @abc.abstractmethod
 def onValue(self):
  pass


class BooleanBackupTweak(BackupTweak):
 _OFF_VALUE = b'\x00'
 _ON_VALUE = b'\x01'

 def __init__(self, backend, name):
  super(BooleanBackupTweak, self).__init__(backend, name, True)

 def offValue(self):
  return self._OFF_VALUE

 def onValue(self):
  return self._ON_VALUE


class RecLimitTweak(BackupTweak):
 _OFF_VALUE = bytes([0, 29, 50]) # 29m50s
 _ON_VALUE = bytes([13, 1, 0]) # 13h01m00s

 def __init__(self, backend):
  super(RecLimitTweak, self).__init__(backend, 'recLimit', False)

 def offValue(self):
  return bytearray(self._OFF_VALUE)

 def onValue(self):
  return bytearray(self._ON_VALUE)

 def enabled(self):
  target = self._ON_VALUE if type(self).onValue is RecLimitTweak.onValue else self.onValue()
  return self.read() == target

 def strValue(self):
  val = self.read()
  hours, minutes, seconds = val if isinstance(val, (bytes, bytearray)) else bytearray(val)
  return '%dh %02dm %02ds' % (hours, minutes, seconds)


class RecLimit4kTweak(BackupTweak):
 _OFF_VALUE = dump16le(5 * 60) # 5m00s
 _ON_VALUE = dump16le(0x7fff) # 9h06m07s

 def __init__(self, backend):
  super(RecLimit4kTweak, self).__init__(backend, 'recLimit4k', False)

 def offValue(self):
  return self._OFF_VALUE

 def onValue(self):
  return self._ON_VALUE

 def strValue(self):
  limit = parse16le(self.read())
  hours = limit // 3600
  minutes = (limit - (hours * 3600)) // 60
  seconds = limit % 60
  return '%dh %02dm %02ds' % (hours, minutes, seconds)


class LanguageTweak(BackupTweak):
 BACKUP_LANG_ENABLED = 1
 BACKUP_LANG_DISABLED = 2

 def __init__(self, backend):
  super(LanguageTweak, self).__init__(backend, 'language', False)
  self._onCache = None
  self._offCache = None

 def _getLangBytes(self, region):
  enabled = self.BACKUP_LANG_ENABLED
  disabled = self.BACKUP_LANG_DISABLED
  return bytes([enabled if l else disabled for l in self._backup.getDefaultLanguages(region)])

 def _onBytes(self):
  key = (self.BACKUP_LANG_ENABLED, self.BACKUP_LANG_DISABLED)
  if self._onCache is None or self._onCache[0] != key:
   self._onCache = (key, self._getLangBytes('ALLLANG'))
  return self._onCache[1]

 def _offBytes(self):
  region = self._backup.getRegion()
  key = (region, self.BACKUP_LANG_ENABLED, self.BACKUP_LANG_DISABLED)
  if self._offCache is None or self._offCache[0] != key:
   self._offCache = (key, self._getLangBytes(region[region.index('_')+1:]))
  return self._offCache[1]

 def available(self):
  try:
   val = self.read()
   enabled = self.BACKUP_LANG_ENABLED
   disabled = self.BACKUP_LANG_DISABLED
   for v in (val if isinstance(val, (bytes, bytearray)) else bytearray(val)):
    if v != enabled and v != disabled:
     return False
   self.offValue()
   return True
  except:
   return False

 def _getLangs(self, region):
  return bytearray(self._getLangBytes(region))

 def offValue(self):
  return bytearray(self._offBytes())

 def onValue(self):
  return bytearray(self._onBytes())

 def enabled(self):
  target = self._onBytes() if type(self).onValue is LanguageTweak.onValue else self.onValue()
  return self.read() == target

 def strValue(self):
  val = self.read()
  raw = val if isinstance(val, (bytes, bytearray)) else bytearray(val)
  enabled = self.BACKUP_LANG_ENABLED
  active = raw.count(enabled) if isinstance(enabled, int) and 0 <= enabled <= 255 else sum(1 for l in raw if l == enabled)
  return '%d / %d languages activated' % (active, len(raw))


class TweakInterface:
 def __init__(self, backend):
  self.backend = backend
  self._tweaks = OrderedDict()

  try:
   self.backupPatch = BackupPatchDataInterface(self.backend)
  except:
   self.backupPatch = None
   return

  backup = BackupInterface(self.backupPatch)
  self.addTweak('recLimit', 'Disable video recording limit', RecLimitTweak(backup))
  self.addTweak('recLimit4k', 'Disable 4K video recording limit', RecLimit4kTweak(backup))
  self.addTweak('language', 'Unlock all languages', LanguageTweak(backup))
  self.addTweak('palNtscSelector', 'Enable PAL / NTSC selector & warning', BooleanBackupTweak(backup, 'palNtscSelector'))
  self.addTweak('usbAppInstaller', 'Enable USB app installer', BooleanBackupTweak(backup, 'usbAppInstaller'))

 def addTweak(self, name, desc, tweak):
  self._tweaks[name] = (desc, tweak)

 def available(self, name):
  return self._tweaks[name][1].available()

 def enabled(self, name):
  return self._tweaks[name][1].enabled()

 def setEnabled(self, name, enabled):
  self._tweaks[name][1].setEnabled(enabled)

 def strValue(self, name):
  return self._tweaks[name][1].strValue()

 def getTweaks(self):
  for name, (desc, tweak) in self._tweaks.items():
   if tweak.available():
    yield name, desc, tweak.enabled(), tweak.strValue()

 def apply(self):
  if self.backupPatch:
   patch = BackupPatchDataInterface(self.backend)
   patch.setPatch(self.backupPatch.getPatch())
   patch.setProtection(True)
   patch.apply()
