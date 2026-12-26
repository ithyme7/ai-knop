package nl.lokaal.aiknop;

import android.os.FileObserver;
import android.os.Handler;
import java.util.concurrent.atomic.AtomicBoolean;

/** Optional wakeup on this one already-open private descriptor.
 *  Events only accelerate the usual read; CRC, sequence, deadline and
 *  current-link checks remain in ModelLink. Timers work on every device. */
final class ReplyWake {
    private final Handler handler;
    private Runnable pending;
    private FileObserver observer;
    private final AtomicBoolean queued=new AtomicBoolean();
    private volatile boolean closed;
    ReplyWake(Handler handler){this.handler=handler;}
    void watch(int fd){
        if(closed||observer!=null||fd<0)return;
        try{
            observer=new FileObserver("/proc/self/fd/"+fd,FileObserver.MODIFY){
                @Override public void onEvent(int kind,String path){if((kind&FileObserver.MODIFY)!=0)signal();}
            };
            observer.startWatching();
        }catch(RuntimeException denied){
            if(observer!=null)try{observer.stopWatching();}catch(RuntimeException ignored){}
            observer=null; // optional on vendor kernels/SELinux policies
        }
    }
    void schedule(Runnable next,long delay){
        cancel();
        if(closed)return;
        pending=next;
        handler.postDelayed(fire,Math.max(1,delay));
    }
    private final Runnable fire=()->{
        Runnable run=pending;pending=null;
        if(!closed&&run!=null)run.run();
    };
    void cancel(){
        handler.removeCallbacks(fire);
        pending=null;
    }
    private final Runnable deliver=this::deliverEvent;
    private void deliverEvent(){
        queued.set(false);
        if(closed||pending==null)return;
        handler.removeCallbacks(fire);
        fire.run();
    }
    private void signal(){
        if(!closed&&queued.compareAndSet(false,true)&&!handler.post(deliver))queued.set(false);
    }
    void close(){
        closed=true;cancel();
        handler.removeCallbacks(deliver);queued.set(false);
        if(observer!=null)try{observer.stopWatching();}catch(RuntimeException ignored){}
        observer=null;
    }
}
