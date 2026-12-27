"""Admit the second known signed synthetic app in the disposable observer only."""
import hashlib,sys
from pathlib import Path
BEFORE='a8fa05a16b8d6d33ca23c82fb9dc0b9590bcf4debf0aafdde3dfbb97e39153d7'
AFTER='ecc63e8ac9cecea29adc2db9cf89ddb1e452df1e237cacb2b44a47f846ecdc32'
def patch(path):
    if path.is_symlink() or path.parent.name!='admitted-observer-source' or path.name!='StudyObserver.java':raise ValueError('not disposable admitted observer')
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==BEFORE
    old=b'\xe2\x80\x99 in Routeproef Atlas[.]");'
    new=b'\xe2\x80\x99 in Routeproef (?:Atlas|Kompas)[.]");'
    stage=b'            require(GOAL.matcher(sample).matches(),"closed_goal");'
    stage2=b'            stage="closed_goal";\n            require(GOAL.matcher(sample).matches(),stage);'
    assert raw.count(old)==raw.count(stage)==1
    changed=raw.replace(old,new).replace(stage,stage2)
    assert hashlib.sha256(changed).hexdigest()==AFTER
    path.write_bytes(changed)
    print(f'finite Atlas or Kompas admission, diagnostic stage: {BEFORE} -> {AFTER}')
if __name__=='__main__':patch(Path(sys.argv[1]))
