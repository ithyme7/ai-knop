import hashlib,os,tempfile,unittest
from pathlib import Path
from verify_inventory import snapshot,signer_from,badging_from,permission_lines,BASELINE_APP,ATLAS
CERT='a'*64
SIGN='Verifies\nVerified using v2 scheme (APK Signature Scheme v2): true\nNumber of signers: 1\nSigner #1 certificate SHA-256 digest: '+CERT+'\n'
class Controls(unittest.TestCase):
    def test_exact_signer(self):
        signer_from(SIGN,CERT)
        for bad in (SIGN.replace('true','false'),SIGN.replace('signers: 1','signers: 2'),
                    SIGN.replace(CERT,'b'*64),SIGN.replace('Signer #1','Signer #2'),
                    SIGN+'Signer #2 certificate SHA-256 digest: '+CERT+'\n',
                    SIGN.replace('Number of signers: 1\n','')):
            with self.assertRaises(ValueError):signer_from(bad,CERT)
    def test_package_version_and_permissions(self):
        s="package: name='nl.lokaal.aiknop' versionCode='66' versionName='10.6' compileSdkVersion='35'"
        badging_from(s,BASELINE_APP)
        with self.assertRaises(ValueError):badging_from(s,ATLAS)
        with self.assertRaises(ValueError):badging_from(s.replace("10.6","10.7"),BASELINE_APP)
        self.assertEqual(permission_lines("package: nl.routeproef.atlas\n",ATLAS[0]),[])
        with self.assertRaises(ValueError):permission_lines("package: other\n",ATLAS[0])
        self.assertEqual(permission_lines("package: nl.lokaal.aiknop\nuses-permission-sdk-23: name='x'\n",BASELINE_APP[0]),
                         ["uses-permission-sdk-23: name='x'"])
    def test_snapshot_and_changed_input(self):
        with tempfile.TemporaryDirectory() as name:
            d=Path(name);src=d/'src';src.write_bytes(b'host-fixture-not-apk')
            h=hashlib.sha256(src.read_bytes()).hexdigest()
            self.assertEqual(snapshot(src,d/'checked',h),len(src.read_bytes()))
            self.assertEqual((d/'checked').read_bytes(),src.read_bytes())
            with self.assertRaises(ValueError):snapshot(src,d/'wrong','b'*64)
            link=d/'link';link.symlink_to(src)
            with self.assertRaises(OSError):snapshot(link,d/'symlink',h)
            fifo=d/'fifo';os.mkfifo(fifo)
            with self.assertRaises(ValueError):snapshot(fifo,d/'not-regular',h)
if __name__=='__main__':unittest.main()
