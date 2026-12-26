package nl.lokaal.aiknop;
import android.graphics.*;
import android.view.*;
import android.view.accessibility.*;
import static android.view.ViewGroup.LayoutParams.*;
import static android.view.WindowManager.LayoutParams.*;
import static nl.lokaal.aiknop.Controls.*;

/** The overlay gets only the bounds of the docked keyboard, never its nodes.
 * A short, coalesced recheck covers keyboards that finish resizing after
 * TYPE_WINDOWS_CHANGED. The idle service never polls the screen. */
final class KeyboardDock {
    final Controls c;
    int ime,available,wide,shortWidth,span,keyboardTop;
    int correction,correctedIme=-1,correctedHeight=-1,correctedAvailable=-1;
    final int[] headerLocation=new int[2];
    boolean queued,left,joined;
    void move(){
        left=!left;
        apply(true);
    }
    private final Runnable refresh=this::refreshNow,settle=this::settleNow,align=this::alignNow;
    private void refreshNow(){queued=false;if(!c.closing&&relevant()){measure();apply(false);}}
    private void settleNow(){
        if(c.closing||!relevant())return;
        measure();apply(false);
        scheduleAlign();
    }
    private void alignNow(){
        if(c.closing||!joined||c.mode!=WRITE||!c.root.isAttachedToWindow()||
           c.header.getHeight()==0||c.params==null)return;
        c.header.getLocationOnScreen(headerLocation);
        int delta=keyboardTop-(headerLocation[1]+c.header.getHeight());
        // Correct small OEM/window-inset discrepancies using the actual rendered
        // geometry after the keyboard has settled, never while a task is executing.
        delta=Dock.correction(delta,correction,Math.max(1,c.dp(1)),c.params.y,c.params.height,available);
        if(delta==0)return;
        int target=c.params.y+delta;
        int old=c.params.y;c.params.y=target;
        try{c.wm.updateViewLayout(c.root,c.params);correction+=delta;}
        catch(RuntimeException ignored){c.params.y=old;}
    }
    private void scheduleAlign(){c.root.removeCallbacks(align);c.root.postOnAnimation(align);}
    KeyboardDock(Controls c){this.c=c;}
    void attach(){
        c.root.setOnApplyWindowInsetsListener((v,i)->{changed();return i;});
        c.root.setWindowInsetsAnimationCallback(new WindowInsetsAnimation.Callback(
            WindowInsetsAnimation.Callback.DISPATCH_MODE_CONTINUE_ON_SUBTREE){
            @Override public WindowInsets onProgress(WindowInsets insets,java.util.List<WindowInsetsAnimation> animations){
                if(c.mode==WRITE||c.mode==PICK_APPS)
                    for(WindowInsetsAnimation animation:animations)
                        if((animation.getTypeMask()&WindowInsets.Type.ime())!=0){changed();break;}
                return insets;
            }
        });
        measure();apply(true);
    }
    void close(){
        c.root.removeCallbacks(refresh);c.root.removeCallbacks(settle);c.root.removeCallbacks(align);queued=false;
        c.root.setWindowInsetsAnimationCallback(null);
    }
    void changed(){
        if(c.closing||queued||c.root==null||!relevant())return;
        queued=true;c.root.postOnAnimation(refresh);
        c.root.removeCallbacks(settle);c.root.postDelayed(settle,245);
    }
    private boolean relevant(){
        return c.mode==WRITE||c.mode==PICK_APPS||c.mode==CARD||
           (c.mode==LIVE||c.mode==LIVE_PAUSE)&&c.liveBottom;
    }
    void measure(){
        WindowMetrics m=c.wm.getCurrentWindowMetrics();Rect screen=m.getBounds();
        WindowInsets in=m.getWindowInsets();
        Insets bars=in.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());
        int w=screen.width()-bars.left-bars.right;
        span=w;
        available=screen.height()-bars.top-bars.bottom;
        wide=Math.min(c.dp(488),w-c.dp(12));shortWidth=Math.min(wide,c.dp(246));
        c.barWidth=wide;
        int inset=in.isVisible(WindowInsets.Type.ime())?in.getInsets(WindowInsets.Type.ime()).bottom:0;
        int top=0,bottom=0,width=0;
        try{
            for(AccessibilityWindowInfo window:c.getWindows()){
                if(window.getType()!=AccessibilityWindowInfo.TYPE_INPUT_METHOD||
                    window.getDisplayId()!=Display.DEFAULT_DISPLAY)continue;
                Rect box=new Rect();window.getBoundsInScreen(box);
                top=box.top-screen.top;bottom=box.bottom-screen.top;width=box.width();break;
            }
        }catch(RuntimeException ignored){}
        ime=Dock.keyboard(screen.height(),screen.width(),bars.bottom,top,bottom,width,inset,Math.max(1,c.dp(1)));
        keyboardTop=screen.bottom-bars.bottom-ime;
    }
    void apply(boolean forced){
        if(c.closing||c.params==null||!forced&&!relevant())return;
        WindowManager.LayoutParams p=c.params;
        int mode=c.mode;
        boolean idle=mode==IDLE,writing=mode==WRITE,live=mode==LIVE||mode==LIVE_PAUSE;
        boolean sheet=mode==CARD||mode==PICK_APPS;
        // Never put an inactive full-width bar over another app's editor/IME.
        boolean small=idle;
        boolean lower=writing||sheet||live&&c.liveBottom;
        boolean full=sheet||mode==DRAW||mode==REVIEW||mode==POINT;
        int height=c.dp(live?97:56);
        boolean flush=Dock.join(writing||mode==PICK_APPS,ime,available,height);
        int width=flush?span:small?(c.tucked?Math.min(shortWidth,c.dp(172)):shortWidth):wide;
        if(joined!=flush){
            correction=0;correctedIme=-1;
            joined=flush;
            c.header.setBackground(flush?Neon.strip(c):Neon.frame(c));
            c.header.seam(flush);
            c.idlePrompt();
        }
        int gravity=(small?(left?Gravity.START:Gravity.END):Gravity.CENTER_HORIZONTAL)|(lower?Gravity.BOTTOM:Gravity.TOP);
        int y=lower?Dock.offset(available,height,ime,flush?0:c.dp(5)):small?c.dp(4):0;
        int x=small?c.dp(6):0;
        int nextHeight=sheet?Math.max(height,available-y):full?MATCH_PARENT:height;
        if(writing&&c.reply!=null){
            int space=Math.max(0,available-y-height-c.dp(5));
            nextHeight+=c.reply.height(width,Math.min(space,c.dp(420)));
        }
        // A top anchor avoids bottom-gravity ambiguity when a focusable accessibility
        // overlay and the IME both apply navigation-bar insets. Keep all reply content
        // above the editor; the editor's bottom is exactly the docked keyboard's top.
        if(flush){
            gravity=Gravity.TOP|Gravity.CENTER_HORIZONTAL;
            nextHeight=Math.min(nextHeight,Math.max(height,available-ime));
            y=Dock.editorTop(available,ime,nextHeight);
            if(correctedIme!=ime||correctedHeight!=nextHeight||correctedAvailable!=available){
                correction=0;correctedIme=ime;correctedHeight=nextHeight;correctedAvailable=available;
            }
            y=Math.max(0,Math.min(available-nextHeight,y+correction));
        }
        int nextWidth=full?MATCH_PARENT:width;
        if(!forced&&p.width==nextWidth&&p.height==nextHeight&&p.x==x&&p.y==y&&p.gravity==gravity&&
           c.header.getLayoutParams().width==width)return;
        p.width=nextWidth;p.height=nextHeight;p.gravity=gravity;p.x=x;p.y=y;
        p.setFitInsetsTypes(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());
        p.softInputMode=SOFT_INPUT_ADJUST_NOTHING;
        if(c.header.getLayoutParams().width!=width){c.header.getLayoutParams().width=width;c.header.requestLayout();}
        if(!c.root.isAttachedToWindow())return;
        try{c.wm.updateViewLayout(c.root,p);}catch(RuntimeException ex){c.close();c.disableSelf();}
    }
}
