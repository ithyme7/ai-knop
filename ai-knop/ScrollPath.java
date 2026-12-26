package nl.lokaal.aiknop;

import android.graphics.Rect;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;
import java.util.concurrent.Executor;

/** One running scroll, its origin and one position sample. A redraw, a new
 * list or a moving playhead cannot undo the repeat guard. Nothing persists. */
final class ScrollPath {
    private static final long MAX_EVENT_AGE=1250;
    // A collapsing address bar changes the viewport height. For motion
    // evidence only, tolerate that vertical inset for the same node.
    // Dispatch still requires two identical new target rectangles.
    static boolean sameLane(LiveScreen.Hit a,LiveScreen.Hit b){
        return a!=null&&b!=null&&a.sameTarget(b)&&sameSurface(a,b);
    }
    // A scroll may reach the end: only the opposite action remains.
    // The control itself, app, window and viewport must still match.
    static boolean sameSurface(LiveScreen.Hit a,LiveScreen.Hit b){
        if(a==null||b==null||!"scroll".equals(a.option.type)||!"scroll".equals(b.option.type)||
            a.control==null||!a.control.equals(b.control)||a.app!=b.app)return false;
        Rect u=a.box,v=b.box;
        if(u==null||v==null||u.left!=v.left||u.right!=v.right)return false;
        int longest=Math.max(u.bottom-u.top,v.bottom-v.top);
        int overlap=Math.min(u.bottom,v.bottom)-Math.max(u.top,v.top);
        return u.equals(v)||longest>0&&overlap*4L>=longest*3L;
    }
    private static final class Sample {
        final LiveScreen.Hit origin;
        final String pkg;
        final int window,direction;
        final long sent;
        final int previous,range,previousEnd;
        final boolean previousPixels;
        AccessibilityEvent pending;
        int offset=-1,extent,lastIndex=-1;
        boolean pixels,sealed,opposite,displaced;
        volatile int revision,verified=-1;
        long lastEvent;
        boolean acknowledged(){return sealed&&verified==revision;}
        Sample(LiveScreen.Hit h,String pkg,int window,long sent,Sample prior){
            origin=h;this.pkg=pkg;this.window=window;this.sent=sent;
            direction=h.action==AccessibilityNodeInfo.ACTION_SCROLL_FORWARD?1:-1;
            if(prior!=null&&prior.sameContainer(h,pkg,window)){
                previous=prior.offset;range=prior.extent;previousPixels=prior.pixels;previousEnd=prior.lastIndex;
            }else{previous=previousEnd=-1;range=0;previousPixels=false;}
        }
        boolean sameContainer(LiveScreen.Hit hit,String packageName,int id){
            return acknowledged()&&!opposite&&id==window&&pkg.equals(packageName)&&sameSurface(origin,hit);
        }
        boolean matches(LiveScreen.Hit hit,String packageName,int id){
            return acknowledged()&&!opposite&&id==window&&pkg.equals(packageName)&&sameLane(origin,hit);
        }
        void discard(){if(pending!=null){pending.recycle();pending=null;}}
    }
    private Sample step;
    void clear(){
        if(step!=null)step.discard();
        step=null;
    }
    void arm(LiveScreen.Hit h,String pkg,int window,long sent){
        Sample prior=step;
        clear();
        if("scroll".equals(h.option.type)&&h.control!=null&&
           (h.action==AccessibilityNodeInfo.ACTION_SCROLL_FORWARD||h.action==AccessibilityNodeInfo.ACTION_SCROLL_BACKWARD))
            step=new Sample(h,pkg,window,sent,prior);
    }
    void event(AccessibilityEvent e){
        Sample s=step;
        if(s==null||e.getEventType()!=AccessibilityEvent.TYPE_VIEW_SCROLLED||
           e.getWindowId()!=s.window||e.getPackageName()==null||!s.pkg.contentEquals(e.getPackageName())||
           e.getEventTime()<s.sent||e.getEventTime()-s.sent>MAX_EVENT_AGE)return;
        // Invalidate every prior verification immediately. A smooth scroll
        // often emits a final position while we are reading. It can only be
        // used after another complete scan and checking the new source.
        if(s.sealed){
            s.revision++;s.sealed=false;
            if(e.getEventTime()-s.sent>650)s.opposite=true;
        }
        if(e.getEventTime()<s.lastEvent)s.opposite=true;
        s.lastEvent=e.getEventTime();
        int at=e.getScrollY(),max=e.getMaxScrollY();
        boolean pixels=max>0&&at>=0&&at<=max;
        if(!pixels){
            at=e.getFromIndex();max=e.getItemCount()-1;
            if(at<0||max<1||at>max||e.getToIndex()<at||e.getToIndex()>max)return;
        }
        int delta=e.getScrollDeltaY();
        // -1 is also Android's unset value. Virtual web nodes
        // supply absolute offsets without populating this field. Do not
        // count -1 either as proof of movement or as a reversal. The
        // monotonically checked offsets still catch a real one-pixel turn.
        boolean directed=delta!=0&&delta!=-1&&delta!=Integer.MIN_VALUE&&pixels;
        if(directed&&Integer.signum(delta)!=s.direction)s.opposite=true;
        if(s.offset!=-1&&(pixels!=s.pixels||max<s.extent||Integer.compare(at,s.offset)==-s.direction))
            s.opposite=true;
        s.discard();
        s.pending=AccessibilityEvent.obtain(e);
        s.offset=at;s.extent=max;s.pixels=pixels;s.lastIndex=pixels?-1:e.getToIndex();
        // For the first observation only, Android may report displacement
        // from the action's starting position as a signed delta.
        s.displaced=s.previous<0?directed&&Integer.signum(delta)==s.direction&&
            at-(long)delta>=0&&at-(long)delta<=max:
            s.previousPixels==pixels&&s.range<=max&&Integer.compare(at,s.previous)==s.direction;
    }
    void beforeScan(Executor scanner){
        Sample s=step;
        if(s==null||s.sealed)return;
        s.sealed=true;
        AccessibilityEvent copy=s.pending;s.pending=null;
        if(copy==null)return;
        if(s.opposite){copy.recycle();return;}
        final int revision=s.revision;
        // getSource may block on another process. Use the same serial
        // worker as the next tree read, never the main/STOP thread.
        try{
            scanner.execute(()->{
                try{
                    AccessibilityNodeInfo source=copy.getSource();
                    if(source!=null&&s.origin.control.equals(source))s.verified=revision;
                }catch(RuntimeException ignored){/* no evidence */}
                finally{copy.recycle();}
            });
        }catch(RuntimeException ignored){copy.recycle();}
    }
    // A list or web page can report only an absolute index or offset.
    // A single initial sample may establish a baseline for
    // the next comparison. It is not displacement or a repeat exemption.
    boolean initialIndex(LiveScreen.Hit h,String pkg,int window){
        Sample s=step;
        return s!=null&&s.previous<0&&s.extent>0&&s.matches(h,pkg,window)&&
            (s.direction>0?s.offset>0:s.offset>=0&&s.offset<s.extent);
    }
    // Numeric diagnostics for the offline hardware fixture. No coordinates,
    // app identities or labels are persisted.
    int loss(LiveScreen.Hit h,String pkg,int window){
        Sample s=step;
        if(s==null)return 0;
        if(s.opposite)return 1;
        if(s.offset<0)return 2;
        if(!s.sealed)return 3;
        if(!s.acknowledged())return 4;
        if(!s.matches(h,pkg,window))return 5;
        if(!s.displaced)return s.previous<0?6:7;
        return 8;
    }
    boolean pending(){return step!=null;}
    // A single early notification with position zero may come before
    // motion starts. Let another event arrive before using a fallback.
    boolean settling(long now){
        Sample s=step;
        if(s==null||s.opposite||now<s.sent||now-s.sent>=540)return false;
        return !s.acknowledged()||!s.displaced&&!(s.previous<0&&s.extent>0&&
                  (s.direction>0?s.offset>0:s.offset>=0&&s.offset<s.extent));
    }
    // Reading all rows requires more than a change of position. A jump
    // can be valid when locating one title, but never proves coverage.
    // On the climb to the start no frames have been collected yet.
    boolean contiguous(boolean fromStart){
        Sample s=step;
        if(s==null||s.opposite||!s.acknowledged())return false;
        if(s.direction<0)return true;
        if(s.previous<0&&!fromStart)return true;
        if(s.pixels){
            Rect b=s.origin.box;
            return b!=null&&b.bottom>b.top&&
                (long)s.offset-Math.max(s.previous,0)<=(long)b.bottom-b.top+2;
        }
        // List indices are inclusive. The first item after a page may
        // equal (previous last + 1), including with recycled rows.
        return s.previous<0||s.previousEnd>=0&&s.offset<=(long)s.previousEnd+1;
    }
    boolean movedIn(LiveScreen screen){
        Sample s=step;
        if(s==null||!s.acknowledged()||s.opposite)return false;
        boolean initial=s.previous<0&&s.extent>0&&
            (s.direction>0?s.offset>0:s.offset>=0&&s.offset<s.extent);
        if(!s.displaced&&!initial)return false;
        for(LiveScreen.Hit h:screen.hits)
            if(s.sameContainer(h,screen.pkg,screen.window))return true;
        return false;
    }
    boolean advanced(LiveScreen.Hit h,String pkg,int window){
        Sample s=step;
        return s!=null&&s.displaced&&!s.opposite&&s.matches(h,pkg,window);
    }
    boolean advanced(LiveScreen screen){
        if(step!=null)for(LiveScreen.Hit h:screen.hits)
            if("scroll".equals(h.option.type)&&advanced(h,screen.pkg,screen.window))return true;
        return false;
    }
}
