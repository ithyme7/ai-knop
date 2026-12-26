"""Run ReplyWake on Android from Termux. Only uses a disposable loopback file."""
from pathlib import Path
import argparse, os, subprocess as sp, tempfile

ROOT=Path(__file__).resolve().parents[1]
def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--android-jar',type=Path,required=True)
    opt=parser.parse_args()
    jar=opt.android_jar.resolve(strict=True)
    runtime=Path('/system/bin/app_process')
    if not runtime.is_file():parser.error('Run in Termux on the device')
    with tempfile.TemporaryDirectory(prefix='reply-check-') as name:
        dest=Path(name)
        def run(*cmd,**kwargs):
            sp.run(cmd,check=True,timeout=60,cwd=ROOT/'ai-knop',**kwargs)
        run('javac','--release','8','-cp',jar,'-d',dest,'ReplyWake.java','tests/ReplyTrial.java')
        archive=dest/'reply.jar'
        run('d8','--min-api','31','--lib',jar,'--output',archive,*sorted((dest/'nl/lokaal/aiknop').glob('*.class')))
        archive.chmod(0o400)
        env=dict(os.environ,CLASSPATH=str(archive))
        for key in ('LD_PRELOAD','LD_LIBRARY_PATH'):env.pop(key,None)
        output=sp.check_output([runtime,'/system/bin','nl.lokaal.aiknop.ReplyTrial',dest],
                               env=env,timeout=45,text=True)
        if 'OK | 80 exact reads, STOP' not in output:
            raise SystemExit('Android returned no complete measurements')
        print(output,end='')

if __name__=='__main__':main()
