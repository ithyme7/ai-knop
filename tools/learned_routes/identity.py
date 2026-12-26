"""Reference local identity issuer; callable by the trusted Android adapter only.

Use a device-local secret stored in app-private storage. Raw package/signing
identity, OS profile serial and version never enter the planner or route DB.
"""
import hashlib
import hmac
import re
from .scope import Scope, positive_code

PACKAGE = re.compile(r'[A-Za-z][A-Za-z0-9_]*(?:\.[A-Za-z][A-Za-z0-9_]*)*\Z')


class ScopeIssuer:
    def __init__(self, secret):
        if type(secret) is not bytes or len(secret)<32:
            raise ValueError('local secret unavailable')
        self._secret=secret

    def _code(self, domain, value):
        result=int.from_bytes(hmac.digest(self._secret,domain+b'\0'+value,'sha256')[:8],'big') & ((1<<63)-1)
        if not result:raise ValueError('local identity unavailable')
        return result

    def issue(self, package, signer_sha256, profile_serial, version_code):
        # Package names are supplied by Android, not a displayed app label.
        # A profile can have serial zero; unknown/removed is represented by -1.
        if (type(package) is not str or len(package)>255 or not PACKAGE.fullmatch(package)
                or type(signer_sha256) is not bytes or len(signer_sha256)!=32
                or type(profile_serial) is not int or not 0<=profile_serial<2**63
                or not positive_code(version_code)):
            return None
        try:
            app=self._code(b'app',package.encode('ascii')+b'\0'+signer_sha256)
            profile=self._code(b'profile',profile_serial.to_bytes(8,'big'))
            version=self._code(b'version',version_code.to_bytes(8,'big'))
            return Scope(app,profile,version)
        except ValueError:
            return None
