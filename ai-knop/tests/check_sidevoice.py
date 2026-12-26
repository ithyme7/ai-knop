"""Run the actual SideVoice entry with fake Android lifecycle and fake speech.
No microphone, system settings or real side key is touched."""
import subprocess as sp
import tempfile
from pathlib import Path
from xml.etree import ElementTree as ET
src=Path(__file__).resolve().parents[1]
android='{http://schemas.android.com/apk/res/android}'
manifest=ET.parse(src/'AndroidManifest.xml')
activity=next(x for x in manifest.iter('activity') if x.get(android+'name')=='.SideVoice')
assert activity.get(android+'permission')=='android.permission.START_TASKS_FROM_RECENTS'
assert activity.get(android+'excludeFromRecents')=='true'
assert not any('RECORD_AUDIO' in x.get(android+'name','') for x in manifest.iter('uses-permission'))
files={
'android/app/Activity.java':'''package android.app;
public class Activity {
 public static android.content.Intent intent;
 public static boolean done;
 public void onCreate(android.os.Bundle b){}
 public android.content.Intent getIntent(){return intent;}
 public <T> T getSystemService(Class<T> c){
  try{return c.getDeclaredConstructor().newInstance();}catch(Exception e){throw new AssertionError();}
 }
 public void finish(){done=true;}
}''',
'android/content/Intent.java':'''package android.content;
public class Intent {
 public static final String ACTION_MAIN="main";
 public static final int FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY=1;
 public String action=ACTION_MAIN; public int flags;
 public String getAction(){return action;}public int getFlags(){return flags;}
}''',
'android/os/Bundle.java':"package android.os; public class Bundle{}",
'android/os/SystemClock.java':"package android.os; public class SystemClock{public static long now;public static long uptimeMillis(){return now;}}",
'android/app/KeyguardManager.java':"package android.app; public class KeyguardManager{public static boolean locked;public boolean isKeyguardLocked(){return locked;}}",
'android/os/PowerManager.java':"package android.os; public class PowerManager{public static boolean on=true;public boolean isInteractive(){return on;}}",
'android/widget/Toast.java':'''package android.widget; public class Toast{public static final int LENGTH_LONG=1;
 public static Toast makeText(Object x,String y,int i){return new Toast();}public void show(){}}''',
'TestSide.java':'''package nl.lokaal.aiknop;
import android.app.*;
import android.content.Intent;
import android.os.*;
class VoiceMain {
 static int starts;
 static void launch(Activity caller){starts++;}
 static boolean stopActive(){return false;}
}
class Controls {
 static final int WRITE=1;
 boolean closing,visible=true;
 int mode,stops,spoken,hints;
 String input;
 Runnable pending;
 static Controls instance=new Controls();
 SidePress side=new SidePress();
 StopGate gate=new StopGate();
 Controls actions=this,helper=this;
 boolean stopReady(){return visible&&!KeyguardManager.locked&&PowerManager.on;}
 static boolean busy(){return instance.mode!=0;}
 void stopNow(){mode=0;side.clear();gate.pressed(SystemClock.now);stops++;}
 void postDelayed(Runnable r,int delay){if(delay>100)throw new AssertionError();pending=r;}
 void listen(){spoken++;mode=5;}
 void hint(String s){hints++;}
}
public class TestSide{
 static int n;
 static void ok(boolean b){if(!b)throw new AssertionError("case "+n);n++;}
 static void trigger(){trigger(new Intent(),null);}
 static void trigger(Intent launch,Bundle b){
   Activity.intent=launch;Activity.done=false;new SideVoice().onCreate(b);ok(Activity.done);
 }
 public static void main(String[] args){
  Controls c=Controls.instance;
  trigger(null,null);trigger(new Intent(),new Bundle());
  Intent bad=new Intent();bad.action="foo";trigger(bad,null);
  bad.action=Intent.ACTION_MAIN;bad.flags=1;trigger(bad,null);
  KeyguardManager.locked=true;trigger();KeyguardManager.locked=false;
  PowerManager.on=false;trigger();PowerManager.on=true;
  c.visible=false;trigger();c.visible=true;
  ok(VoiceMain.starts==0);
  Controls.instance=null;trigger();Controls.instance=c;ok(VoiceMain.starts==1);
  ok(c.pending==null&&c.spoken==0);
  trigger();ok(c.side.queued());Runnable first=c.pending;
  trigger();ok(!c.side.queued()&&c.stops==1);
  first.run();ok(c.spoken==0);
  trigger();ok(!c.side.queued());
  SystemClock.now=350;trigger();first.run();ok(c.spoken==0);
  c.pending.run();c.pending.run();ok(c.spoken==1);
  trigger();ok(c.stops==2);
  SystemClock.now=800;trigger();c.gate.invalidate();c.pending.run();ok(c.spoken==1);
  trigger();KeyguardManager.locked=true;c.pending.run();KeyguardManager.locked=false;ok(c.spoken==1);
  trigger();c.mode=1;c.input="mijn eigen tekst";c.pending.run();trigger();
  ok(c.mode==1&&c.hints==1&&c.input.equals("mijn eigen tekst")&&c.spoken==1);
  c.input="";trigger();ok(c.spoken==2);
  for(int mode=2;mode<=13;mode++){
    c.mode=mode;trigger();ok(c.mode==0&&c.stops==mode+1&&c.spoken==2);
  }
  SystemClock.now=1600;trigger();c.stopNow();c.pending.run();ok(c.spoken==2);
  SystemClock.now=2000;trigger();Controls.instance=new Controls();c.pending.run();ok(c.spoken==2);
  System.out.println(n+" SideVoice checks OK including lock, STOP, unsent text and deferred start");
 }
}'''}
with tempfile.TemporaryDirectory() as h:
    d=Path(h)
    for name,body in files.items():
        f=d/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_text(body)
    sp.run(['javac','-d',str(d),*[str(d/x) for x in files],*[str(src/(x+'.java')) for x in ('SideVoice','SidePress','StopGate')]],check=True,cwd=d)
    sp.run(['java','-cp',str(d),'nl.lokaal.aiknop.TestSide'],check=True,cwd=d)
