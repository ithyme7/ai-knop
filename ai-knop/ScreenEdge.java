package nl.lokaal.aiknop;

import android.graphics.Canvas;
import android.graphics.PixelFormat;
import android.os.SystemClock;
import android.view.*;
import static android.view.ViewGroup.LayoutParams.MATCH_PARENT;
import static android.view.WindowManager.LayoutParams.*;

/** Optional trusted accessibility overlay carrying no user data or touch targets.
 * Attached once per interaction; a decorative failure never stops Controls. */
final class ScreenEdge {
    private final Controls c;
    private final EdgeMotion motion=new EdgeMotion();
    private EdgeView view;
    private boolean queued,failed,animate;
    private final Runnable reconcile=()->{queued=false;sync();};
    ScreenEdge(Controls owner){c=owner;}
    private boolean wanted(){return !c.closing&&c.mode!=Controls.IDLE&&c.root!=null&&c.root.isShown()
        &&c.unlocked()&&EdgeArt.enabled(c);}
    void mode(){
        if(c.mode==Controls.IDLE){failed=false;clear();return;}
        if(view!=null||queued||failed||c.root==null)return;
        // Deferred window creation is not on the submit or model callback's critical path.
        queued=true;c.root.post(reconcile);
    }
    private void sync(){
        if(!wanted()||failed||view!=null)return;
        EdgeView next=new EdgeView();
        WindowManager.LayoutParams p=new WindowManager.LayoutParams(MATCH_PARENT,MATCH_PARENT,
            TYPE_ACCESSIBILITY_OVERLAY,FLAG_NOT_TOUCHABLE|FLAG_NOT_FOCUSABLE|FLAG_NOT_TOUCH_MODAL|FLAG_LAYOUT_IN_SCREEN|FLAG_HARDWARE_ACCELERATED,
            PixelFormat.TRANSLUCENT);
        p.gravity=Gravity.TOP|Gravity.START;p.setFitInsetsTypes(0);
        p.layoutInDisplayCutoutMode=LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
        p.setTitle("AI-knop randlicht");
        try{
            c.wm.addView(next,p);view=next;animate=EdgeArt.animate(c);motion.open(SystemClock.uptimeMillis());
            next.invalidate();
        }catch(RuntimeException failure){
            failed=true;
            try{if(next.getParent()!=null)c.wm.removeViewImmediate(next);}catch(RuntimeException ignored){}
            view=null;
        }
    }
    boolean showing(){return view!=null&&view.isShown()&&view.isAttachedToWindow();}
    void edit(){if(view!=null&&animate){motion.edit(SystemClock.uptimeMillis());view.invalidate();}}
    void send(){if(view!=null&&animate){motion.send(SystemClock.uptimeMillis());view.invalidate();}}
    void refresh(){clear();failed=false;mode();}
    void clear(){
        if(c.root!=null)c.root.removeCallbacks(reconcile);
        queued=false;motion.clear();animate=false;
        EdgeView old=view;view=null;
        if(old!=null)try{if(old.getParent()!=null)c.wm.removeViewImmediate(old);}catch(RuntimeException ignored){}
    }
    private final class EdgeView extends View {
        final EdgeArt art=new EdgeArt(c);
        EdgeView(){super(c);setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS);
            setClickable(false);setFocusable(false);}
        @Override protected void onDraw(Canvas canvas){
            if(view!=this||!isShown())return;
            long now=SystemClock.uptimeMillis();
            // The border becomes static after short pulses; cap full-display redraws at ~30Hz.
            boolean moving=animate&&isHardwareAccelerated();
            art.draw(canvas,getWidth(),getHeight(),21f,moving?motion.intensity(now):0f,
                moving?motion.rotation(now):0f,true);
            if(moving&&motion.moving(now))postInvalidateDelayed(32);
        }
    }
}
