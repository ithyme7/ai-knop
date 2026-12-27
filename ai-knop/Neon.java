package nl.lokaal.aiknop;
import android.content.Context;
import android.graphics.*;
import android.graphics.drawable.*;
import android.content.res.ColorStateList;
import android.widget.TextView;

/** Native matte surfaces and vector icons. Transient edge effects live separately. */
final class Neon {
    static final int BLACK=0xff080b0f, PANEL=0xff10171b, WELL=0xff17232a,
        ICE=0xff70fff1, BLUE=0xff56ddff, VIOLET=0xffaa86ff, FOG=0xffb7bfd7,
        PINK=0xffff6484, LINE=0xff293a42;
    static final int LABEL=0, MIC=1, MORE=2, GO=3, WAVE=4;
    static int dp(Context c,float d){return Math.round(c.getResources().getDisplayMetrics().density*d);}
    static GradientDrawable surface(Context c,int fill,int edge,float radius){
        GradientDrawable g=new GradientDrawable();g.setColor(fill);g.setCornerRadius(dp(c,radius));
        if(edge!=0)g.setStroke(Math.max(1,dp(c,1)),edge);
        return g;
    }
    static GradientDrawable gradient(Context c,int left,int right,float radius){
        GradientDrawable g=new GradientDrawable(GradientDrawable.Orientation.TL_BR,new int[]{left,right});
        g.setCornerRadius(dp(c,radius));return g;
    }
    static Drawable tap(Drawable base){
        return new RippleDrawable(ColorStateList.valueOf(0x33b8fffb),base,null);
    }
    static Drawable frame(Context c){
        GradientDrawable edge=new GradientDrawable(GradientDrawable.Orientation.LEFT_RIGHT,
            new int[]{0xff316b70,0xff38555b,0xff624539});
        edge.setCornerRadius(dp(c,25));
        LayerDrawable layers=new LayerDrawable(new Drawable[]{edge,surface(c,BLACK,0,24)});
        int n=Math.max(2,dp(c,1.3f));layers.setLayerInset(1,n,n,n,n);return layers;
    }
    // A flush seam along the IME. The accent is confined to the top edge.
    static Drawable strip(Context c){
        float r=dp(c,15);
        float[] radii={r,r,r,r,0,0,0,0};
        GradientDrawable top=new GradientDrawable(GradientDrawable.Orientation.LEFT_RIGHT,
                new int[]{0xff397e7d,0xff32575d,0xff824e36});
        top.setCornerRadii(radii);
        GradientDrawable panel=new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,
                new int[]{0xff131c21,0xff080b0f});
        panel.setCornerRadii(radii);
        LayerDrawable layers=new LayerDrawable(new Drawable[]{top,panel});
        layers.setLayerInset(1,0,Math.max(2,dp(c,1.4f)),0,0);
        return layers;
    }
    static class Key extends TextView{
        private int icon;
        private final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
        Key(Context c){super(c);}
        void face(int kind,String hint,int fill,int color,int edge){
            icon=kind;setContentDescription(hint);setTextColor(color);
            setBackground(tap(kind==GO?gradient(getContext(),ICE,BLUE,18):surface(getContext(),fill,edge,18)));
            invalidate();
        }
        @Override protected void onDraw(Canvas canvas){
            if(icon==LABEL){super.onDraw(canvas);return;}
            float d=getResources().getDisplayMetrics().density;
            canvas.save();canvas.translate(getWidth()*.5f,getHeight()*.5f);canvas.scale(d,d);
            p.setStyle(Paint.Style.STROKE);p.setColor(getCurrentTextColor());
            p.setStrokeWidth(2.15f);p.setStrokeCap(Paint.Cap.ROUND);
            if(icon==MIC){
                canvas.drawRoundRect(-4,-10,4,3,4,4,p);
                canvas.drawArc(-8,-9,8,7,0,180,false,p);
                canvas.drawLine(0,7,0,10,p);canvas.drawLine(-3,10,3,10,p);
            }else if(icon==MORE){
                p.setStyle(Paint.Style.FILL);for(int x=-7;x<=7;x+=7)canvas.drawCircle(x,0,2,p);
            }else if(icon==GO){
                canvas.drawLine(0,8,0,-8,p);canvas.drawLine(-7,-1,0,-8,p);canvas.drawLine(7,-1,0,-8,p);
            }else{
                float[] h={3,8,13,6,9,3};
                for(int i=0;i<6;i++){
                    p.setColor(i<2?ICE:i<4?BLUE:EdgeArt.AMBER);
                    int x=i*6-15;p.setStrokeWidth(3.8f);canvas.drawLine(x,-h[i],x,h[i],p);
                }
            }
            canvas.restore();
        }
    }
}
