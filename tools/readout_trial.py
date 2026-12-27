"""Run Android text pairing from the installed app on fictional nodes.

In Termux this uses Android's runtime without launching any activity. It
measures the cost of processing generated accessibility nodes, not the
cost of collecting them from another app. No screen/window is opened.
"""
import argparse
import json
import os
from pathlib import Path
import random
import re
import subprocess as sp
import tempfile

ROOT=Path(__file__).resolve().parents[1]
PACKAGE='nl.lokaal.aiknop'

def installed():
    packages=sp.check_output(['pm','list','packages','--user','0','--show-versioncode',PACKAGE],text=True,timeout=12)
    match=re.search(r'^package:'+re.escape(PACKAGE)+r' versionCode:(\d+)$',packages,re.M)
    if not match or int(match[1])<81:
        raise RuntimeError('AI-knop 12.1 or later required')
    paths=sp.check_output(['pm','path','--user','0',PACKAGE],text=True,timeout=12)
    base=next(Path(line.partition(':')[2]) for line in paths.splitlines() if line.endswith('/base.apk'))
    # Only load code already built and tested here.
    local=Path.home()/'ai-knop/AI-knop.apk'
    if not base.is_file() or base.read_bytes()!=local.read_bytes():
        raise RuntimeError('Installed and local APK differ')
    return int(match[1]),base

def pair(seed, repeats=100, cards=False):
    from rejoin_trial import example
    version,apk=installed()
    if version<83:
        raise RuntimeError('This harness requires AI-knop 12.3 or later')
    pages=[page[2] for page in example(seed)[1]]
    data=json.dumps(pages,ensure_ascii=False,separators=(',',':'))
    src=Path.home()/'ai-knop'
    jar=src/'android.jar'
    runtime=Path('/system/bin/app_process')
    with tempfile.TemporaryDirectory(prefix='art-readout-') as name:
        dest=Path(name)
        archive=dest/'trial.jar'
        sp.run(['javac','--release','8','-cp',str(jar)+':'+str(src/'classes'),
                '-d',dest,ROOT/'ai-knop/tests/ReadoutTrial.java'],check=True,timeout=45)
        sp.run(['d8','--min-api','31','--lib',jar,'--output',archive,
                *sorted((dest/'nl/lokaal/aiknop').glob('*.class'))],check=True,timeout=45)
        archive.chmod(0o400)
        env=dict(os.environ,CLASSPATH=str(archive)+':'+str(apk))
        for key in ('LD_PRELOAD','LD_LIBRARY_PATH'):env.pop(key,None)
        output=sp.check_output([runtime,'/system/bin','nl.lokaal.aiknop.ReadoutTrial',str(repeats),'cards' if cards else 'plain'],
                               env=env,input=data+'\n',timeout=90,text=True)
        result=json.loads(output)
    if result['pages']!=pages or result['pairs']!=repeats*3:
        raise ValueError('Readout did not match generated labels')
    return dict(result,version=version,seed=seed,cards=cards,channel='Android runtime, synthetic accessibility nodes')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed',type=int)
    parser.add_argument('--repeats',type=int,default=100)
    parser.add_argument('--cards',action='store_true')
    args=parser.parse_args()
    seed=args.seed if args.seed is not None else random.SystemRandom().getrandbits(32)
    result=pair(seed,args.repeats,args.cards)
    result.pop('pages')
    print(json.dumps(result))
