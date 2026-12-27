"""Expand only the closed observer case-ID admission for predeclared held-out IDs.
Do not modify the observer's actual approval, STOP, output, or clocks.
The original shared observer is not edited; the owned AVD build uses a temp copy.
"""
import hashlib,sys
from pathlib import Path
from grade_heldout import IDS
ORIGINAL_HASH='136426063cc2477ae7ebcaddc30c80f5e2ca48466f13f0d2f8b2211ae442d935'
OLD='case-00(?:0[0-3]|2[0-3])'
NEW='case-(?:00(?:0[4-7]|2[0-3])|01(?:0[4-7]|2[0-3]))'
def rewrite(raw):
    if hashlib.sha256(raw).hexdigest()!=ORIGINAL_HASH:raise AssertionError('original independent observer changed')
    old=raw.decode('utf-8')
    token='variant.matches("'+OLD+'")'
    if old.count(token)!=1:raise AssertionError('unexpected observer entry guard')
    new=old.replace(token,'variant.matches("'+NEW+'")')
    if new.replace('variant.matches("'+NEW+'")',token)!=old:raise AssertionError('unexpected observer edit')
    return new
def main(root,out):
    base=root/'tools/route20x/ci/full-literal-entry'
    out.mkdir(parents=True,exist_ok=False)
    (out/'StudyObserver.java').write_text(rewrite((base/'StudyObserver.java').read_bytes()))
    (out/'AndroidManifest.xml').write_bytes((base/'AndroidManifest.xml').read_bytes())
    build=(base/'build-observer.sh').read_text()
    old='src="$root/tools/route20x/ci/full-literal-entry"'
    if build.count(old)!=1:raise AssertionError('observer build recipe changed')
    (out/'build-observer.sh').write_text(build.replace(old,'src="$(cd "$(dirname "$0")" && pwd)"'))
    print('Independent held-out observer cases:',','.join(k for group in IDS for k in group))
if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit('usage: prepare_observer.py ROOT FRESH_TMP_FOLDER')
    main(*map(Path,sys.argv[1:]))
