package nl.lokaal.aiknop;

import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.accessibility.AccessibilityEvent;

/**
 * Wake one read for a just accepted local step. A redraw is an optional
 * wakeup, never evidence of success. All scan results still go through the
 * regular UI handler, window checks, task epoch and STOP before any action.
 */
final class ReceiptClock {
    // Share the display queue. Passing a pending traversal with createAsync
    // caused 59 retries in 74 steps on a real phone. Even an early event
    // schedules a normal message, never a read ahead of a redraw barrier.
    private final Handler reader=new Handler(Looper.getMainLooper());
    private Runnable pending;
    private String pkg;
    private int window;
    private long since,due;
    private boolean early,scrolled;
    interface Read { void check(boolean early,boolean scrolled); }
    void cancel(){
        if(pending!=null)reader.removeCallbacks(pending);
        pending=null;pkg=null;window=-1;
    }
    void arm(int window,String pkg,long dispatched,Read read){
        cancel();
        this.window=window;this.pkg=pkg;since=dispatched;
        early=scrolled=false;
        due=SystemClock.uptimeMillis()+ReflexPath.CHECK_AFTER;
        pending=new Runnable(){
            public void run(){
                if(this!=pending)return;
                pending=null;
                read.check(early,scrolled);
            }
        };
        reader.postDelayed(pending,ReflexPath.CHECK_AFTER);
    }
    void event(AccessibilityEvent e){
        if(pending==null||e.getWindowId()!=window||e.getPackageName()==null||
           !pkg.contentEquals(e.getPackageName())||e.getEventTime()<since)return;
        int kind=e.getEventType();
        if(kind==AccessibilityEvent.TYPE_VIEW_SCROLLED){scrolled=true;return;}
        if(early||scrolled||kind!=AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED||
            SystemClock.uptimeMillis()>=due)return;
        early=true;
        reader.removeCallbacks(pending);
        reader.post(pending);
    }
}

