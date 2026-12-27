#!/usr/bin/env python3
"""Materialize two independent observers in one disposable observer APK source.
Read measurement is unchanged; only add the existing post-clock close/STOP
cleanup from the navigation observer. Class name is the only nav change.
"""
import argparse,subprocess,re
from pathlib import Path
FROZEN='4ef1287804cd19b0877f70c5ff4618ff51050184'
def blob(repo,path):
    return subprocess.check_output(['git','-C',str(repo),'show',FROZEN+':'+path],text=True)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('checkout',type=Path);p.add_argument('output',type=Path);a=p.parse_args()
    a.output.mkdir(parents=True,exist_ok=False)
    read=blob(a.checkout,'tools/route20x/ci/full-exact-command/StudyObserver.java')
    nav=blob(a.checkout,'tools/route20x/ci/full-literal-reapproval/StudyObserver.java')
    start=nav.index('                // Restore idle only AFTER recording the measured result.')
    end=nav.index('            }\n            report.put("ui_state_first_seen_ns"',start)
    cleanup=nav[start:end]
    anchor='            }\n            report.put("ui_state_first_seen_ns",stateReport());'
    assert read.count(anchor)==1
    (a.output/'StudyObserver.java').write_text(read.replace(anchor,cleanup+anchor))
    (a.output/'NavObserver.java').write_text(re.sub(r'\bStudyObserver\b','NavObserver',nav))
    manifest=blob(a.checkout,'tools/route20x/ci/full-exact-command/AndroidManifest.xml')
    assert manifest.count('</manifest>')==1
    manifest=manifest.replace('</manifest>','  <instrumentation android:name="nl.routeproef.observer.NavObserver" android:targetPackage="nl.routeproef.observer" android:label="Synthetic navigation observer"/>\n</manifest>')
    (a.output/'AndroidManifest.xml').write_text(manifest)
if __name__=='__main__':main()
