"""Provides the server part of the functionality used to download apps over USB"""

import json

from . import constants
from .. import xpd

def parsePostData(data):
 """Parses the data submitted by the camera to the portal url

 Returns:
  {
   'accountinfo': {
    'signinid': 'appstore email address',
    'accountid': 'appstore portal id',
    'registered': '1',
   },
   'applications': [{
    'name': 'application name',
    'version': 'application version',
   }, ...],
   'deviceinfo': {
    'deviceid': 'device id',
    'fwversion': 'firmware version',
    'productcode': 'product code',
    'name': 'camera name',
    'battery': 'battery level',
    'freespace': 'free space',
    'storagetotalsize': 'total space',
   },
   'session': {
    'correlationid': 'correlation id',
   },
   'profileversion': {
    'version': '1',
   },
  }
 """
 return json.loads(data.decode('latin1'))

_CIC_CACHE = {}
_INSTALL_JSON_CACHE = {}
_EMPTY_JSON_RESPONSE = b'{"actions": []}'

def getXpdResponse(correlation, url):
 """Creates an xpd file which points the camera to the supplied portal url"""
 if type(url) is str:
  cic = _CIC_CACHE.get(url)
  if cic is None:
   cic = xpd.calculateChecksum(url.encode('latin1'))
   if len(_CIC_CACHE) >= 64:
    _CIC_CACHE.pop(next(iter(_CIC_CACHE)))
   _CIC_CACHE[url] = cic
  if (type(correlation) is str
    and '\n' not in url and '\r' not in url and '%' not in url
    and '\n' not in correlation and '\r' not in correlation and '%' not in correlation):
   try:
    return ('[%s]\nTCD = %s\nTKN = %s\nCIC = %s\n\n' % (
     xpd.constants.sectionName, url, correlation, cic
    )).encode('latin1')
   except UnicodeEncodeError:
    pass
 else:
  cic = xpd.calculateChecksum(url.encode('latin1'))
 return xpd.dump({
  'TCD': url,
  'TKN': correlation,
  'CIC': cic,
 })

def getJsonInstallResponse(appName, spkUrl):
 """Creates the response that has to be returned by the portal url to install the given app"""
 cacheable = type(appName) is str and type(spkUrl) is str
 if cacheable:
  key = (appName, spkUrl)
  cached = _INSTALL_JSON_CACHE.get(key)
  if cached is not None:
   return cached
 res = json.dumps({"actions": [{
  "command": "dlandinstall",
  "args": spkUrl,
  "attrs": [{
   "attrname": "appname",
   "attrvalue": appName,
  }],
 }]}).encode('latin1')
 if cacheable:
  if len(_INSTALL_JSON_CACHE) >= 64:
   _INSTALL_JSON_CACHE.pop(next(iter(_INSTALL_JSON_CACHE)))
  _INSTALL_JSON_CACHE[key] = res
 return res

def getJsonResponse():
 """Creates the response that has to be returned by the portal url if no more actions have to be taken"""
 return _EMPTY_JSON_RESPONSE
