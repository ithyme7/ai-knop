import unittest
from learned_routes.identity import ScopeIssuer
from learned_routes.scope import Scope

class IdentityTests(unittest.TestCase):
    def test_exact_package_signer_profile_version_isolation(self):
        key=b'x'*32;signer=b'y'*32;issuer=ScopeIssuer(key)
        args=('fictional.atlas',signer,0,10)
        reference=issuer.issue(*args)
        self.assertIsInstance(reference,Scope)
        self.assertEqual(reference,ScopeIssuer(key).issue(*args))
        for changed in [('fictional.atlas2',signer,0,10),('fictional.atlas',b'z'*32,0,10),
                        ('fictional.atlas',signer,1,10),('fictional.atlas',signer,0,11)]:
            self.assertNotEqual(reference,issuer.issue(*changed))
        self.assertNotEqual(reference,ScopeIssuer(b'z'*32).issue(*args))
        self.assertNotIn('fictional',repr(reference))

    def test_missing_trusted_identity_returns_no_scope(self):
        with self.assertRaises(ValueError):ScopeIssuer(b'short')
        issuer=ScopeIssuer(b'x'*32)
        args=['fictional.atlas',b'y'*32,0,10]
        for idx,bad in [(0,'Atlas app'),(0,None),(0,'fictional/atlas'),(1,b'bad'),(1,None),
                        (2,-1),(2,True),(2,None),(3,0),(3,None),(3,True)]:
            altered=args.copy();altered[idx]=bad
            self.assertIsNone(issuer.issue(*altered))
