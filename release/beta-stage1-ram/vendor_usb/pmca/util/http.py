"""Some methods to make HTTP requests"""

from urllib.parse import *
from urllib.request import *

_UNSET = object()
_SSL_CONTEXT = None
_SSL_CONTEXT_INIT = False
_DEFAULT_OPENER = None


class HttpResponse(object):
 __slots__ = ('url', '_data', 'raw_data', 'headers')
 _fields = ('url', 'data', 'raw_data', 'headers')

 def __init__(self, url, data=_UNSET, raw_data=b'', headers=None):
  self.url = url
  self._data = data
  self.raw_data = raw_data
  self.headers = {} if headers is None else headers

 @property
 def data(self):
  if self._data is _UNSET:
   self._data = self.raw_data.decode(self.headers.get('charset', 'latin1'))
  return self._data

 def _as_tuple(self):
  return (self.url, self.data, self.raw_data, self.headers)

 def __iter__(self):
  yield self.url
  yield self.data
  yield self.raw_data
  yield self.headers

 def __len__(self):
  return 4

 def __getitem__(self, index):
  if isinstance(index, slice):
   return self._as_tuple()[index]
  if index < 0:
   index += 4
  if index == 0:
   return self.url
  if index == 1:
   return self.data
  if index == 2:
   return self.raw_data
  if index == 3:
   return self.headers
  raise IndexError('HttpResponse index out of range')

 def __eq__(self, other):
  if isinstance(other, HttpResponse):
   return self._as_tuple() == other._as_tuple()
  if isinstance(other, tuple):
   return self._as_tuple() == other
  return NotImplemented

 def __repr__(self):
  return 'HttpResponse(url=%r, data=%r, raw_data=%r, headers=%r)' % self._as_tuple()


def _get_ssl_context():
 global _SSL_CONTEXT, _SSL_CONTEXT_INIT
 if _SSL_CONTEXT is None and not _SSL_CONTEXT_INIT:
  _SSL_CONTEXT_INIT = True
  try:
   import ssl
   try:
    import certifi
    cafile = certifi.where()
   except ImportError:
    cafile = None
   _SSL_CONTEXT = ssl.create_default_context(cafile=cafile)
  except Exception:
   _SSL_CONTEXT = None
 return _SSL_CONTEXT


def _get_opener(auth=None, full_url=None):
 global _DEFAULT_OPENER
 if not auth:
  if _DEFAULT_OPENER is None:
   ctx = _get_ssl_context()
   handlers = [HTTPSHandler(context=ctx)] if ctx is not None else []
   _DEFAULT_OPENER = build_opener(*handlers)
  return _DEFAULT_OPENER
 manager = HTTPPasswordMgrWithDefaultRealm()
 manager.add_password(None, full_url, auth[0], auth[1])
 handlers = [HTTPBasicAuthHandler(manager), HTTPDigestAuthHandler(manager)]
 ctx = _get_ssl_context()
 if ctx is not None:
  handlers.append(HTTPSHandler(context=ctx))
 return build_opener(*handlers)


def get(url, data=None, headers=None, cookies=None, auth=None):
 if data:
  url = str(url) + '?' + urlencode(data)
 return request(url, None, headers, cookies, auth)


def post(url, data, headers=None, cookies=None, auth=None):
 return request(url, data, headers, cookies, auth)


def request(url, data=None, headers=None, cookies=None, auth=None):
 req_headers = dict(headers) if headers else {}
 if cookies:
  req_headers['Cookie'] = '; '.join(quote(k) + '=' + quote(v) for (k, v) in cookies.items())
 req = Request(str(url), data, req_headers)
 opener = _get_opener(auth, req.get_full_url() if auth else None)
 with opener.open(req) as response:
  resp_url = urlparse(response.geturl())
  resp_headers = dict(response.headers)
  raw_contents = response.read()
 return HttpResponse(resp_url, _UNSET, raw_contents, resp_headers)
