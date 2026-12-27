import unittest
from mutate import config,valid_pin
class Enrollment(unittest.TestCase):
    def test_default_is_disabled(self):
        value=config(0,'','')
        self.assertIn('API=0',value);self.assertIn('BUILD="", CERT=""',value)
    def test_partial_and_injection_refused(self):
        for api in (0,34,35,36,37):
            for build in ('','0'*64,'A'*64,'f'*63,'f'*65,'";\nstatic int hacked=1;','a'*64):
                for cert in ('','0'*64,'b'*64):
                    if (api,build,cert)==(0,'','') or api in (35,36) and valid_pin(build) and valid_pin(cert):continue
                    with self.assertRaises(ValueError):config(api,build,cert)
    def test_explicit_and_exact(self):
        for api in (35,36):
            value=config(api,'a'*64,'b'*64)
            self.assertIn(f'API={api}',value);self.assertIn('BUILD="'+'a'*64+'"',value)
if __name__=='__main__':unittest.main()
