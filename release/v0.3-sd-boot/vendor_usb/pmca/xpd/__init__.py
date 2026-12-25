"""Methods for reading and writing xpd files"""

try:
 from Cryptodome.Hash import HMAC, SHA256
except ImportError:
 from Crypto.Hash import HMAC, SHA256

from configparser import ConfigParser
from io import StringIO

from . import constants

def parse(data):
 """Parses an xpd file

 Returns:
  A dict containing the properties
 """
 text = data.decode('latin1')
 secName = constants.sectionName
 if secName != 'DEFAULT' and '%' not in text:
  sec = '[' + secName + ']'
  inSec = False
  items = {}
  for line in text.split('\n'):
   if not line or line == '\r':
    continue
   if '\r' in line:
    if line[-1] == '\r' and '\r' not in line[:-1]:
     line = line[:-1]
    else:
     inSec = None
     break
   c0 = line[0]
   if c0.isspace() or c0 == '#' or c0 == ';':
    inSec = None
    break
   if c0 == '[':
    if not inSec and line.rstrip() == sec:
     inSec = True
     continue
    inSec = None
    break
   if not inSec:
    inSec = None
    break
   eq = line.find('=')
   if eq <= 0:
    inSec = None
    break
   k = line[:eq].rstrip()
   if ':' in k or k in items:
    inSec = None
    break
   items[k] = line[eq + 1:].strip()
  if inSec:
   return items
 config = ConfigParser()
 config.optionxform = str
 config.read_file(StringIO(text))
 return dict(config.items(constants.sectionName))

def dump(items):
 """Builds an xpd file"""
 config = ConfigParser()
 config.optionxform = str
 config.add_section(constants.sectionName)
 for k, v in items.items():
  config.set(constants.sectionName, k, v)
 f = StringIO()
 config.write(f)
 return f.getvalue().encode('latin1')

def calculateChecksum(data):
 """The function used to calculate CIC checksums for xpd files"""
 return HMAC.new(constants.cicKey, data, SHA256).hexdigest()
