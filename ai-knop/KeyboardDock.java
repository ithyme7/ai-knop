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
    int ime,available,wide,shortWidth,span;
    boolean queued,away,left,joined;
    void move(){
        if(ime>0)away=!away;else left=!left;
        apply(true);
    }
    private final Runnable refresh=()->{queued=false;measure();apply(false);};
    private final Runnable settle=()->{measure();apply(false);};
    KeyboardDock(Controls c){this.c=c;}
    void attach(){
        c.root.setOnApplyWindowInsetsListener((v,i)->{changed();return i;});
        measure();apply(true);
    }
    void close(){
        c.root.removeCallbacks(refresh);c.root.removeCallbacks(settle);queued=false;
    }
    void changed(){
        if(c.closing||queued||c.root==null||!relevant())return;
        queued=true;c.root.postOnAnimation(refresh);
        c.root.removeCallbacks(settle);c.root.postDelayed(settle,245);
    }
    private boolean relevant(){
        return c.mode==IDLE||c.mode==WRITE||c.mode==PICK_APPS||c.mode==CARD||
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
        int inset=in.getInsets(WindowInsets.Type.ime()).bottom;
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
        if(ime==0)away=false;
    }
    void apply(boolean forced){
        if(c.closing||c.params==null||!forced&&!relevant())return;
        WindowManager.LayoutParams p=c.params;
        int mode=c.mode;
        boolean idle=mode==IDLE,writing=mode==WRITE,live=mode==LIVE||mode==LIVE_PAUSE;
        boolean sheet=mode==CARD||mode==PICK_APPS;
        boolean small=idle&&(ime==0||away||c.tucked);
        boolean lower=writing||sheet||idle&&!small||live&&c.liveBottom;
        boolean full=sheet||mode==DRAW||mode==REVIEW||mode==POINT;
        int height=c.dp(live?97:56);
        boolean flush=lower&&ime>0&&!live;
        int width=flush?span:small?(c.tucked?Math.min(shortWidth,c.dp(172)):shortWidth):wide;
        if(joined!=flush){
            joined=flush;
            c.header.setBackground(flush?Neon.strip(c):Neon.frame(c));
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
