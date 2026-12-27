"""Change only the submitted sample in a disposable, independently built observer."""
import hashlib,sys
from pathlib import Path
OLD='final String sample="canonical".equals(variant)?CANONICAL:QUESTION;'
NEW='final String sample="Bedien: "+CANONICAL;'
def main(path):
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()=='c45b22f19e032f6cb56b393331c3da3d78e9b14cdb7d421c2917bd4437a450a7'
    assert raw.count(OLD.encode())==1
    changed=raw.replace(OLD.encode(),NEW.encode())
    assert hashlib.sha256(changed).hexdigest()=='42157e3f4b00e69a7305e63aae0d13f2e9f13345cc99f2e599a788e569c2c618'
    path.write_bytes(changed)
if __name__=='__main__':main(Path(sys.argv[1]))
