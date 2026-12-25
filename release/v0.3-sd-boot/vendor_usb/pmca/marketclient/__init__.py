"""Provides a client to download apps from the PMCA store"""

from collections import namedtuple
import json
import posixpath
import re

from . import constants
from ..util import http
from .. import xpd

import threading

MarketDevice = namedtuple('MarketDevice', 'deviceid, name, serial')
MarketApp = namedtuple('MarketApp', 'id, name, img, price, date')

_deviceRe = re.compile('<div class="camera-manage-box" id="(?P<deviceid>\d*?)">.*?<td class = "w104 h20">(?P<name>.*?)</td>.*?<span class="sirial-hint">Serial:(?P<serial>.*?)</span>', re.DOTALL)
_wsRe = re.compile(r'\s+')
_appsCache = {}
_appsCacheLock = threading.Lock()
_appsKeyLocks = {}

def _decodeJson(resp):
 raw = getattr(resp, 'raw_data', None)
 return json.loads(raw.decode('utf-8') if isinstance(raw, (bytes, bytearray)) else resp.data)

def clearAppsCache():
 with _appsCacheLock:
  _appsCache.clear()
  _appsKeyLocks.clear()

def download(portalid, deviceid, appid):
 """Downloads an app from the PMCA store

 Returns:
  ('file name', 'spk data')
 """
 xpdData = downloadXpd(portalid, deviceid, appid)
 name, url = parseXpd(xpdData)
 return downloadSpk(url)

def getDevices(portalid):
 """Fetches the list of devices for the current user"""
 data = _decodeJson(http.get(constants.baseUrl + '/dialog.php?case=mycamera', cookies = {
  'portalid': portalid,
  'localeid': constants.localeUs,
 }))
 contents = data['mycamera']['contents']
 return [MarketDevice(**m.groupdict()) for m in _deviceRe.finditer(contents)]

def _fetchApps(setname):
 data = _decodeJson(http.get(constants.baseUrl + '/api/api_all_contents.php', data = {
  'setname': setname,
 }, headers = {
  'X-Requested-With': 'XMLHttpRequest',
 }, cookies = {
  'localeid': constants.localeUs,
 }))
 sub = _wsRe.sub
 return tuple(
  MarketApp(app['app_id'], sub(' ', app['app_name']), app['appimg_url'], None if app['app_price'] == 'Free' else app['app_price'], int(app['regist_date']))
  for app in data['contents']
 )

def getApps(devicename=None, useCache=True):
 """Fetches the list of apps compatible with the given device"""
 key = devicename or ''
 if useCache:
  with _appsCacheLock:
   cached = _appsCache.get(key)
   if cached is not None:
    return list(cached)
   keyLock = _appsKeyLocks.get(key)
   if keyLock is None:
    keyLock = threading.Lock()
    _appsKeyLocks[key] = keyLock
  with keyLock:
   with _appsCacheLock:
    cached = _appsCache.get(key)
   if cached is not None:
    return list(cached)
   apps = _fetchApps(key)
   with _appsCacheLock:
    _appsCache[key] = apps
   return list(apps)
 apps = _fetchApps(key)
 with _appsCacheLock:
  _appsCache[key] = apps
 return list(apps)

def downloadXpd(portalid, deviceid, appid):
 """Fetches the xpd file for the given app

 Returns:
  The contents of the xpd file
 """
 return http.get(constants.baseUrl + '/wifixpwd.php', data = {
  'EID': appid,
 }, headers = {
  'User-Agent': constants.cameraUserAgent,
 }, cookies = {
  'portalid': portalid,
  'deviceid': deviceid,
  'localeid': constants.localeUs,
 }).raw_data

def parseXpd(data):
 """Parses an xpd file

 Returns:
  ('file name', 'spk url')
 """
 config = xpd.parse(data)
 return config['FNAME'], config['OUS']

def downloadSpk(url):
 """Downloads an spk file

 Returns:
  ('file name', 'spk data')
 """
 response = http.get(url, auth = (constants.downloadAuthUser, constants.downloadAuthPassword))
 return posixpath.basename(response.url.path), response.raw_data
