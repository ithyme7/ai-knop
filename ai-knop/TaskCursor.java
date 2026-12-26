package nl.lokaal.aiknop;
import android.graphics.*;
import android.os.SystemClock;
import android.view.*;
import static android.view.WindowManager.LayoutParams.*;

/** Non-interactive overlay. Only point at bounds verified by the current task. */
final class TaskCursor extends View {
    private final Paint ink=new Paint(Paint.ANTI_ALIAS_FLAG);
    private final Path arrow=new Path();
    private final float scale;
    private final int[] origin=new int[2];
    private float fromX,fromY,x,y,radius,startRadius;
    private long started;
    private boolean ready,paused;
    private final Controls c;
    private int travel;
    TaskCursor(Controls owner){
        super(owner);c=owner;
        scale=getResources().getDisplayMetrics().density;
        setImportantForAccessibility(IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS);
    }
    boolean attach(){
        if(isAttachedToWindow())return true;
        WindowManager.LayoutParams p=new WindowManager.LayoutParams(MATCH_PARENT,MATCH_PARENT,
            TYPE_ACCESSIBILITY_OVERLAY,FLAG_NOT_TOUCHABLE|FLAG_NOT_FOCUSABLE|FLAG_NOT_TOUCH_MODAL|Recording.secure(),
            PixelFormat.TRANSLUCENT);
        p.gravity=Gravity.TOP|Gravity.START;p.setTitle("AI-knop aanwijzer");
        try{c.wm.addView(this,p);Recording.attach(this);return true;}catch(RuntimeException e){return false;}
    }
    void recordingChanged(){
        if(getParent()==null)return;
        WindowManager.LayoutParams p=(WindowManager.LayoutParams)getLayoutParams();
        p.flags=(p.flags&~FLAG_SECURE)|Recording.secure();
        try{c.wm.updateViewLayout(this,p);}catch(RuntimeException ex){close();}
    }
    void close(){
        Recording.detach(this);
        ready=false;
        try{if(getParent()!=null)c.wm.removeViewImmediate(this);}catch(RuntimeException ignored){}
    }
    void pause(boolean value){paused=value;invalidate();}
    void hide(){ready=false;invalidate();}
    void aim(Rect box){
        aim(box,false);
    }
    void aim(Rect box,boolean fast){
        travel=c.mode==Controls.LIVE?(fast?22:56):335;
        fromX=ready?x:c.field.centerX();fromY=ready?y:c.field.top;
        startRadius=ready?radius:12*scale;
        x=box.centerX();y=box.centerY();
        radius=Math.max(16*scale,Math.min(32*scale,box.height()*.48f));
        started=SystemClock.uptimeMillis();paused=false;ready=true;invalidate();
    }
    void gesture(int startX,int startY,int endX,int endY,int duration){
        fromX=startX;fromY=startY;x=endX;y=endY;
        startRadius=19*scale;radius=13*scale;travel=Math.max(1,duration);
        started=SystemClock.uptimeMillis();paused=false;ready=true;invalidate();
    }
    @Override protected void onDraw(Canvas canvas){
        if(!ready)return;
        long elapsed=SystemClock.uptimeMillis()-started;
        float t=Math.min(1,elapsed/(float)Math.max(1,travel));
        t=t*t*(3-2*t);
        float px=fromX+(x-fromX)*t,py=fromY+(y-fromY)*t;
        float r=startRadius+(radius-startRadius)*t;
        if(!paused)r+=(float)Math.sin(elapsed*.009)*1.5f*scale;
        getLocationOnScreen(origin);canvas.translate(-origin[0],-origin[1]);
        Rect guard=c.protectedStop();
        if(guard==null)return;
        canvas.clipOutRect(guard);
        ink.setStyle(Paint.Style.FILL);
        if(t<1){
            for(int i=6;i>=1;i--){
                float k=Math.max(0,t-i*.028f);
                ink.setColor(Color.argb((7-i)*23,101,242,207));
                canvas.drawCircle(fromX+(x-fromX)*k,fromY+(y-fromY)*k,(7-i)*scale,ink);
            }
        }
        ink.setColor(0x30157388);canvas.drawCircle(px,py,r,ink);
        ink.setStyle(Paint.Style.STROKE);
        ink.setColor(0xc9081724);ink.setStrokeWidth(5*scale);canvas.drawCircle(px,py,r,ink);
        ink.setColor(paused?0xffffd383:Controls.MINT);ink.setStrokeWidth(2.7f*scale);
        canvas.drawCircle(px,py,r,ink);
        ink.setStyle(Paint.Style.FILL);ink.setColor(0xff092136);canvas.drawCircle(px,py,5*scale,ink);
        ink.setColor(Color.WHITE);canvas.drawCircle(px,py,3*scale,ink);
        if(c.mode==Controls.PLAY||c.mode==Controls.LIVE){
            arrow.rewind();arrow.moveTo(px,py);
            arrow.lineTo(px+6*scale,py+20*scale);arrow.lineTo(px+10*scale,py+12*scale);
            arrow.lineTo(px+19*scale,py+10*scale);arrow.close();
            ink.setStyle(Paint.Style.STROKE);ink.setStrokeJoin(Paint.Join.ROUND);
            ink.setStrokeWidth(3*scale);ink.setColor(0xff081525);canvas.drawPath(arrow,ink);
            ink.setStyle(Paint.Style.FILL);ink.setColor(Controls.MINT);canvas.drawPath(arrow,ink);
        }
        if(t<1)postInvalidateOnAnimation();
        else if(!paused&&elapsed<3100)postInvalidateDelayed(45);
    }
}
