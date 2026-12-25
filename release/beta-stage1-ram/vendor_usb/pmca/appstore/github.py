import json
import threading
from ..util import http

_jsonCache = {}
_cacheLock = threading.Lock()
_inflightLocks = {}

def clearCache():
 with _cacheLock:
  _jsonCache.clear()
  _inflightLocks.clear()

def _cloneTop(value):
 if isinstance(value, list):
  return list(value)
 if isinstance(value, dict):
  return dict(value)
 return value

class GithubApi(object):
 def __init__(self, user, repo):
  self.apiBase = 'https://api.github.com'
  self.rawBase = 'https://raw.githubusercontent.com'
  self.user = user
  self.repo = repo

 def _fetchJson(self, endpoint):
  url = '/repos/%s/%s' % (self.user, self.repo) + endpoint
  resp = http.get(self.apiBase + url)
  raw = getattr(resp, 'raw_data', None)
  return json.loads(raw.decode('utf-8') if isinstance(raw, (bytes, bytearray)) else resp.data)

 def request(self, endpoint, useCache=True):
  key = (self.apiBase, self.user, self.repo, endpoint)
  if useCache:
   with _cacheLock:
    if key in _jsonCache:
     return _cloneTop(_jsonCache[key])
    keyLock = _inflightLocks.get(key)
    if keyLock is None:
     keyLock = threading.Lock()
     _inflightLocks[key] = keyLock
   with keyLock:
    with _cacheLock:
     if key in _jsonCache:
      return _cloneTop(_jsonCache[key])
    data = self._fetchJson(endpoint)
    with _cacheLock:
     _jsonCache[key] = data
    return _cloneTop(data)
  data = self._fetchJson(endpoint)
  with _cacheLock:
   _jsonCache[key] = data
  return _cloneTop(data)

 def getFile(self, branch, path):
  resp = http.get(self.rawBase + '/%s/%s/%s/%s' % (self.user, self.repo, branch, path))
  raw = getattr(resp, 'raw_data', None)
  if isinstance(raw, (bytes, bytearray)):
   try:
    return raw.decode('utf-8')
   except UnicodeDecodeError:
    pass
  return resp.data

 def getReleases(self, useCache=True):
  return self.request('/releases', useCache=useCache)
