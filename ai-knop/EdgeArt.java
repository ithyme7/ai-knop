package nl.lokaal.aiknop;

import android.animation.ValueAnimator;
import android.content.Context;
import android.graphics.*;
import android.os.PowerManager;

/** Edge decoration only. No offscreen bitmaps, text or blur layers. */
final class EdgeArt {
    static final int CYAN=0xff62e9e1, AMBER=0xffff914d, LIGHT=0xffc7fffc;
    static boolean enabled(Context c){return c.getSharedPreferences("controls",0).getBoolean("edgeLights",true);}
    static boolean animate(Context c){
        PowerManager power=c.getSystemService(PowerManager.class);
        return enabled(c)&&ValueAnimator.areAnimatorsEnabled()&&(power==null||!power.isPowerSaveMode());
    }
    private final Paint ink=new Paint(Paint.ANTI_ALIAS_FLAG);
    private final RectF rect=new RectF();
    private final Matrix transform=new Matrix();
    private SweepGradient colors;
    private int width,height;
    private final float scale;
    EdgeArt(Context c){scale=c.getResources().getDisplayMetrics().density;ink.setStyle(Paint.Style.STROKE);}
    void draw(Canvas canvas,int w,int h,float radius,float strength,float angle,boolean screen){
        if(w<2||h<2)return;
        if(colors==null||w!=width||h!=height){
            width=w;height=h;
            colors=new SweepGradient(w*.5f,h*.5f,new int[]{CYAN,LIGHT,CYAN,AMBER,AMBER,CYAN},
                new float[]{0f,.12f,.34f,.62f,.78f,1f});
        }
        transform.setRotate(angle,w*.5f,h*.5f);colors.setLocalMatrix(transform);
        ink.setShader(colors);
        float inset=(screen?1.5f:1f)*scale;
        rect.set(inset,inset,w-inset,h-inset);
        if(rect.width()<=0||rect.height()<=0)return;
        float r=Math.min(radius*scale,Math.min(rect.width(),rect.height())*.5f);
        ink.setStrokeWidth((screen?10f:6f)*scale);ink.setAlpha((int)(7+strength*22));
        canvas.drawRoundRect(rect,r,r,ink);
        ink.setStrokeWidth((screen?4.5f:2.8f)*scale);ink.setAlpha((int)(18+strength*55));
        canvas.drawRoundRect(rect,r,r,ink);
        ink.setStrokeWidth((screen?1.5f:1.05f)*scale);ink.setAlpha((int)(87+strength*148));
        canvas.drawRoundRect(rect,r,r,ink);
        ink.setShader(null);
    }
}
