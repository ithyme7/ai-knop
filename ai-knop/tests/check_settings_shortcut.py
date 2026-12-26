"""Verify the settings shortcut with a stub activity manager. The test
cannot open Android Settings or alter any permission."""
from pathlib import Path
import os,pty,tempfile,shutil,termios,subprocess as sp,time
root=Path(__file__).resolve().parents[2]
with tempfile.TemporaryDirectory() as h:
    home=Path(h);scripts=home/'.local/bin';scripts.mkdir(parents=True)
    for name in ('ai','ai-snel'):shutil.copy2(root/'.local/bin'/name,scripts/name)
    am=scripts/'am'
    am.write_text('#!'+shutil.which('bash')+'\nprintf "%s\\n" "$*" >>"$HOME/calls"\n'+
        'if [[ $FAIL == yes && ("$*" == *DETAILS_SETTINGS* || "$*" == *DOUBLE_PRESS_SETTINGS*) ]]; then echo "Error";exit 1;fi\n')
    am.chmod(0o700)
    expected='start -a android.settings.ACCESSIBILITY_DETAILS_SETTINGS -p com.android.settings --es android.intent.extra.COMPONENT_NAME nl.lokaal.aiknop/nl.lokaal.aiknop.Controls'
    fallback='start -a android.settings.ACCESSIBILITY_SETTINGS -p com.android.settings'
    side='start -a com.samsung.android.intent.action.SIDE_KEY_DOUBLE_PRESS_SETTINGS -p com.android.settings'
    parent='start -a com.samsung.android.intent.action.SIDE_KEY_SETTINGS -p com.android.settings'
    for key,fail in [(b'b','no'),(b'B','yes'),(b'z','no'),(b'Z','yes')]:
        (home/'calls').write_text('')
        env=dict(os.environ,PATH=str(scripts)+':'+os.environ['PATH'],HOME=h,FAIL=fail)
        m,s=pty.openpty();termios.tcsetwinsize(s,(13,48))
        p=sp.Popen([str(scripts/'ai-snel')],cwd=h,env=env,stdin=s,stdout=s,stderr=s,start_new_session=True)
        try:
            time.sleep(.25);os.write(m,key)
            assert p.wait(timeout=4)==0
            choices=[side,parent] if key.lower()==b'z' else [expected,fallback]
            assert (home/'calls').read_text().splitlines()==(choices if fail=='yes' else choices[:1])
        finally:
            if p.poll() is None:p.terminate();p.wait(timeout=2)
            os.close(m);os.close(s)
print('AI → b and AI → z open only the requested system settings page, fallbacks OK')
