package nl.lokaal.aiknop;

import android.content.Context;
import android.graphics.*;
import android.os.SystemClock;
import android.widget.EditText;

/** Native Android EditText. The temporary shader affects only the glyph paint;
 * selection, IME composition, cursor, content, validation and submission remain native. */
final class GlowInput extends EditText {
    private final EdgeMotion motion=new EdgeMotion();
    private final Matrix transform=new Matrix();
    private final LinearGradient beam=new LinearGradient(-1f,0f,1f,0f,
        new int[]{0x00ffffff,0xbf62e9e1,Color.WHITE,0xbf62e9e1,0x00ffffff},
        new float[]{0f,.28f,.5f,.72f,1f},Shader.TileMode.CLAMP);
    private final Runnable changed;
    private boolean animated;
    GlowInput(Context c,Runnable changed){super(c);this.changed=changed;}
    @Override protected void onTextChanged(CharSequence value,int start,int before,int count){
        super.onTextChanged(value,start,before,count);
        // Android may invoke this method during super construction. Never retain or forward text.
        if(motion==null||!isAttachedToWindow()||!hasFocus()||(before==0&&count==0))return;
        if(!animated){motion.clear();return;}
        motion.edit(SystemClock.uptimeMillis());
        if(changed!=null)changed.run();
        invalidate();
    }
    @Override protected void onFocusChanged(boolean focused,int direction,Rect previouslyFocusedRect){
        super.onFocusChanged(focused,direction,previouslyFocusedRect);
        if(motion==null)return;
        animated=focused&&EdgeArt.animate(getContext());
        if(!animated)motion.clear();
    }
    @Override protected void onAttachedToWindow(){
        super.onAttachedToWindow();animated=hasFocus()&&EdgeArt.animate(getContext());
    }
    @Override protected void onDraw(Canvas canvas){
        // Keep the native draw path intact, then paint only the transient light
        // on the visible Layout glyphs. Do not rely on Editor's cached text nodes.
        super.onDraw(canvas);
        long now=SystemClock.uptimeMillis();
        android.text.Layout layout=getLayout();
        if(!animated||!isHardwareAccelerated()||!hasFocus()||length()==0||
           !motion.textMoving(now)||layout==null||layout.getLineCount()==0)return;
        float width=Math.max(1,getWidth()-getCompoundPaddingLeft()-getCompoundPaddingRight());
        float left=Math.max(getScrollX(),layout.getLineLeft(0));
        float right=Math.min(getScrollX()+width,layout.getLineRight(0));
        float extent=Math.max(1f,right-left),half=Math.max(12f,extent*.23f);
        float center=left-half+(extent+2f*half)*EdgeMotion.ease(motion.wave(now));
        transform.setScale(half,1f);transform.postTranslate(center,0f);beam.setLocalMatrix(transform);
        Paint paint=layout.getPaint();Shader old=paint.getShader();
        int saved=canvas.save();
        int x=getCompoundPaddingLeft(),y=getTotalPaddingTop();
        canvas.clipRect(x+Math.max(left,center-half),y+getScrollY(),
            x+Math.min(right,center+half),getScrollY()+getHeight()-getTotalPaddingBottom());
        canvas.translate(x,y);
        paint.setShader(beam);
        try{layout.draw(canvas);}finally{paint.setShader(old);canvas.restoreToCount(saved);}
        if(isShown())postInvalidateOnAnimation();
    }
    @Override protected void onDetachedFromWindow(){animated=false;motion.clear();super.onDetachedFromWindow();}
}
