package nl.lokaal.aiknop;

import android.content.Context;
import android.graphics.Canvas;
import android.os.SystemClock;
import android.widget.LinearLayout;

/** Native keyboard-adjacent bar. Redraw only during short visual pulses. */
final class EdgeBar extends LinearLayout {
    private final EdgeMotion motion=new EdgeMotion();
    private final EdgeArt art;
    private boolean joined,active,animate,enabled;
    EdgeBar(Context c){super(c);art=new EdgeArt(c);}
    void seam(boolean value){joined=value;invalidate();}
    void active(boolean value){
        if(active==value)return;
        active=value;enabled=value&&EdgeArt.enabled(getContext());animate=value&&EdgeArt.animate(getContext());
        if(value)motion.open(SystemClock.uptimeMillis());else motion.clear();
        invalidate();
    }
    void edit(){if(active&&animate){motion.edit(SystemClock.uptimeMillis());invalidate();}}
    void send(){if(active&&animate){motion.send(SystemClock.uptimeMillis());invalidate();}}
    void refresh(){enabled=active&&EdgeArt.enabled(getContext());animate=active&&EdgeArt.animate(getContext());if(!animate)motion.clear();invalidate();}
    @Override protected void dispatchDraw(Canvas canvas){
        super.dispatchDraw(canvas);
        if(!active||!enabled)return;
        long now=SystemClock.uptimeMillis();
        boolean moving=animate&&isHardwareAccelerated();
        art.draw(canvas,getWidth(),getHeight(),joined?13f:23f,moving?motion.intensity(now):0f,
            moving?motion.rotation(now):0f,false);
        if(moving&&motion.moving(now)&&isShown())postInvalidateOnAnimation();
    }
    @Override protected void onDetachedFromWindow(){motion.clear();active=false;super.onDetachedFromWindow();}
}
