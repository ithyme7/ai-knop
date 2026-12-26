"""Compile the production optional reply wakeup with deterministic Android stubs."""
from pathlib import Path
import shutil,subprocess,tempfile
ROOT=Path(__file__).resolve().parents[1]
JAVAC=[shutil.which('javac')] if shutil.which('javac') else ['java','-m','jdk.compiler/com.sun.tools.javac.Main']
sources={
'android/os/Handler.java':'''package android.os;
import java.util.*;
public class Handler {
 public final ArrayList<Runnable> jobs=new ArrayList<>();
 public boolean post(Runnable r){jobs.add(r);return true;}
 public boolean postDelayed(Runnable r,long delay){if(delay<1)throw new AssertionError();jobs.add(r);return true;}
 public void removeCallbacks(Runnable r){jobs.removeIf(x->x==r);}
 public void run(){Runnable r=jobs.remove(0);r.run();}
}''',
'android/os/FileObserver.java':'''package android.os;
public abstract class FileObserver {
 public static final int MODIFY=2;
 public static FileObserver last;
 public static boolean denied;
 public String path; public boolean started;
 public FileObserver(String path,int flags){this.path=path;if(flags!=MODIFY)throw new AssertionError();last=this;}
 public abstract void onEvent(int kind,String name);
 public void startWatching(){if(denied)throw new SecurityException();started=true;}
 public void stopWatching(){started=false;}
}''',
'nl/lokaal/aiknop/TestReplyWake.java':'''package nl.lokaal.aiknop;
import android.os.*;
public class TestReplyWake {
 static void check(boolean b){if(!b)throw new AssertionError();}
 public static void main(String[] args){
  Handler h=new Handler();ReplyWake w=new ReplyWake(h);int[] calls={0};Runnable r=()->calls[0]++;
  w.watch(123);FileObserver f=FileObserver.last;
  check(f.started&&f.path.equals("/proc/self/fd/123"));
  w.schedule(r,190);check(h.jobs.size()==1);
  // Coalesce a burst, then ensure the timer and the event cannot both read.
  for(int i=0;i<1000;i++)f.onEvent(2,null);
  check(h.jobs.size()==2);h.jobs.remove(1).run();
  check(calls[0]==1&&h.jobs.isEmpty());
  w.schedule(r,190);h.run();check(calls[0]==2);
  // An unrelated event is not a reply. Cancelled and closed callbacks do not fire.
  w.schedule(r,190);f.onEvent(4,null);check(h.jobs.size()==1);
  f.onEvent(2,null);w.cancel();h.run();check(calls[0]==2);
  w.schedule(r,190);f.onEvent(2,null);w.close();check(!f.started&&h.jobs.isEmpty());
  f.onEvent(2,null);check(h.jobs.isEmpty());
  // An old queued wake can race the timer and the next schedule. It may
  // accelerate the next normal read, but cannot run its callback twice.
  w=new ReplyWake(h);w.watch(321);f=FileObserver.last;
  w.schedule(r,190);f.onEvent(2,null);h.jobs.remove(0).run();
  w.schedule(r,190);h.run();check(calls[0]==4&&h.jobs.isEmpty());
  w.close();
  FileObserver.denied=true;
  w=new ReplyWake(h);w.watch(8);w.schedule(r,190);h.run();
  check(calls[0]==5&&!FileObserver.last.started);w.close();
  System.out.println("OK | compiled optional private reply watcher, burst coalescing, timers, cancellation and permission fallback");
 }
}'''
}
with tempfile.TemporaryDirectory() as d:
    p=Path(d)
    for name,src in sources.items():
        dest=p/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_text(src)
    subprocess.run([*JAVAC,'-source','8','-target','8','-d',d,str(ROOT/'ReplyWake.java'),*[str(p/f) for f in sources]],check=True)
    subprocess.run(['java','-cp',d,'nl.lokaal.aiknop.TestReplyWake'],check=True)

# These wiring assertions intentionally distinguish compiled state-machine
# tests from full-device FileObserver integration, which needs Android.
link=(ROOT/'ModelLink.java').read_text()
assert 'replyWake.watch(file.getFd());' in link
assert 'replyWake.schedule(()->await(ctx,deadline),140)' in link
assert 'c.replyWake.cancel();c.poll.removeCallbacksAndMessages(null);' in link
assert 'replyWake.close();poll.removeCallbacksAndMessages(null);' in link
print('OK | watcher bound to one link, cancel on STOP, close before descriptor release (source contract)')
assert 'replyWake.schedule(()->waitForAnswer(id,deadline,routing),190)' in link
assert 'c.replyWake.schedule(()->c.waitForAnswer(id,deadline),35)' in link
assert 'if(listener==null || closed || seq!=id)return;' in link
assert 'JSONObject obj=received();' in link
print('OK | primary text route and history can consume final replies immediately, with exact sequence checks')
assert 'replyWake.schedule(()->readStep(id,run,tick,deadline,probe+1),delay)' in link
assert 'if(step==null||closed||id!=seq)return;' in link
assert '!run.equals(o.getString("run"))||o.getInt("tick")!=tick' in link
print('OK | early Live reply wakes retain exact run, tick and current callback validation')
assert 'replyWake.schedule(()->waitNote(id,end,n),560)' in link
assert 'replyWake.schedule(()->waitPhoto(id,end),110)' in link
assert 'if(n>shown)note.progress' in link
assert 'if(closed||seq!=id||note==null)return;' in link
assert 'if(closed||seq!=id||picture==null)return;' in link
print('OK | document progress and image completion retain their callback/sequence checks with event wakeups')
