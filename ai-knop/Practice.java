package nl.lokaal.aiknop;

import android.app.*;
import android.content.*;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.os.*;
import android.util.TypedValue;
import android.view.*;
import android.widget.*;

/** Non-exported. Its fixed trial cannot be supplied by an intent or a proposal. */
public class Practice extends Activity {
    static boolean ready;
    private static final Trial.Launch launch=new Trial.Launch();
    static void launch(Activity from, boolean live) {
        if (Controls.busy()){
            Toast.makeText(from,"Tik op STOP om je andere reeks af te sluiten.",Toast.LENGTH_SHORT).show();
            return;
        }
        // Only a click on the visible Start button creates a short-lived ticket.
        long ticket=launch.issue(SystemClock.elapsedRealtimeNanos());
        from.startActivity(new Intent(from,Practice.class)
            .putExtra("ticket",ticket).putExtra("live",live));
    }

    private static final int NAVY=0xff0a1c29, SURFACE=0xff153345, MINT=0xff65f2cf;
    private static final int INK=0xff102737, LIGHT=0xffd0e2e8, RED=0xffbc1932;
    private final Trial trial=new Trial();
    private final Handler timer=new Handler(Looper.getMainLooper());
    private TextView status,count,note,mode;
    private Button probe,start,stop;
    private SwipeArea pad;
    private boolean pending, initialLive;
    private long token;
    private Controls service;
    private Trial.Step press;
    private String detail="";
    private int dp(int n){return Math.round(getResources().getDisplayMetrics().density*n);}
    private GradientDrawable rounded(int color){
        GradientDrawable bg=new GradientDrawable();bg.setColor(color);bg.setCornerRadius(dp(15));return bg;
    }
    private TextView text(String value,int sp,int color){
        TextView t=new TextView(this);t.setText(value);t.setTextSize(sp);t.setTextColor(color);
        t.setGravity(Gravity.CENTER);t.setPadding(0,dp(3),0,dp(3));return t;
    }
    private Button button(String name,int bg,int color){
        Button b=new Button(this);b.setText(name);b.setAllCaps(false);
        b.setTypeface(Typeface.DEFAULT_BOLD);b.setBackground(rounded(bg));b.setTextColor(color);
        b.setPadding(dp(6),0,dp(6),0);
        b.setAutoSizeTextTypeUniformWithConfiguration(12,18,1,TypedValue.COMPLEX_UNIT_SP);
        b.setMaxLines(1);return b;
    }
    private void update(){
        boolean manual=trial.state()==Trial.State.READY&&!pending;
        count.setText(manual?"Tikken  "+trial.taps+"       Swipes  "+trial.swipes
            :"Tik  "+trial.taps+" / 1       Swipes  "+trial.swipes+" / 3");
        status.setText(trial.status());
        boolean running=trial.running()||pending;
        boolean live=trial.state()==Trial.State.READY ? Controls.instance!=null : trial.live();
        mode.setText(live?"OEFENSCHERM   /   BEDIENING":"OEFENSCHERM   /   LOKALE DEMO");
        note.setText(!detail.isEmpty()?detail:running
            ?"Laat de app zelf tikken en vegen. Met STOP breek je de proef af."
            :live
            ?"Alleen de Proefknop en het veegvlak worden gebruikt."
            :"Deze demo blijft in AI-knop. Hij test geen bediening van andere apps.");
        start.setText(running?"Bezig…":trial.state()==Trial.State.READY?"Start proef":"Opnieuw");
        start.setEnabled(!running);start.setAlpha(running?.45f:1f);
        probe.setEnabled(running||trial.state()==Trial.State.READY);
    }
    @Override public void onCreate(Bundle state){
        super.onCreate(state);
        long received=getIntent().getLongExtra("ticket",0);
        pending=launch.consume(received,SystemClock.elapsedRealtimeNanos(),state!=null);
        initialLive=getIntent().getBooleanExtra("live",false);
        boolean compact=getResources().getConfiguration().screenHeightDp<540;
        LinearLayout page=new LinearLayout(this);
        page.setOrientation(LinearLayout.VERTICAL);page.setBackgroundColor(NAVY);
        page.setOnApplyWindowInsetsListener((v,insets)->{
            Insets i=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());
            v.setPadding(i.left+dp(16),i.top+dp(Controls.instance==null?(compact?2:12):62),
                i.right+dp(16),i.bottom+dp(compact?4:12));return insets;
        });
        LinearLayout title=new LinearLayout(this);title.setGravity(Gravity.CENTER_VERTICAL);
        Button back=button("‹  Terug",SURFACE,Color.WHITE);
        back.setOnClickListener(v->{abort("De proef is gestopt.");finish();});
        title.addView(back,new LinearLayout.LayoutParams(dp(86),dp(46)));
        mode=text("",13,MINT);mode.setTypeface(Typeface.DEFAULT_BOLD);
        title.addView(mode,new LinearLayout.LayoutParams(0,-2,1f));page.addView(title);
        LinearLayout stats=new LinearLayout(this);
        stats.setOrientation(compact?LinearLayout.HORIZONTAL:LinearLayout.VERTICAL);
        stats.setGravity(Gravity.CENTER);
        status=text("",21,Color.WHITE);status.setTypeface(Typeface.DEFAULT_BOLD);
        status.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        count=text("",18,MINT);
        for(TextView t:new TextView[]{status,count}){
            t.setAutoSizeTextTypeUniformWithConfiguration(12,t==status?21:18,1,TypedValue.COMPLEX_UNIT_SP);
            t.setMaxLines(1);
            stats.addView(t,new LinearLayout.LayoutParams(compact?0:-1,dp(compact?34:40),compact?1f:0f));
        }
        page.addView(stats);
        LinearLayout field=new LinearLayout(this);
        field.setOrientation(compact?LinearLayout.HORIZONTAL:LinearLayout.VERTICAL);
        field.setGravity(Gravity.CENTER);
        page.addView(field,new LinearLayout.LayoutParams(-1,0,1f));
        probe=button("Proefknop",SURFACE,Color.WHITE);
        probe.setOnTouchListener((v,e)->{
            if(e.getActionMasked()==MotionEvent.ACTION_DOWN)press=trial.active();
            if(e.getActionMasked()==MotionEvent.ACTION_CANCEL)press=null;
            return false;
        });
        probe.setOnClickListener(v->{
            Trial.Step touch=press;press=null;
            if(!pending){trial.observed(touch,true);update();}
        });
        field.addView(probe,new LinearLayout.LayoutParams(compact?0:-1,dp(52),compact?.65f:0f));
        pad=new SwipeArea();pad.setBackground(rounded(SURFACE));pad.setContentDescription("Veegvlak");
        LinearLayout.LayoutParams stretch=new LinearLayout.LayoutParams(compact?0:-1,compact?-1:0,1f);
        stretch.setMargins(dp(compact?10:0),dp(compact?0:10),0,dp(compact?0:8));field.addView(pad,stretch);
        note=text("",15,LIGHT);note.setMaxLines(compact?1:3);
        note.setAutoSizeTextTypeUniformWithConfiguration(11,15,1,TypedValue.COMPLEX_UNIT_SP);
        page.addView(note,new LinearLayout.LayoutParams(-1,dp(compact?26:64)));
        LinearLayout row=new LinearLayout(this);
        row.setPadding(0,dp(8),0,0);
        start=button("Start proef",MINT,INK);start.setFilterTouchesWhenObscured(true);
        start.setOnClickListener(v->begin(Controls.instance!=null));
        stop=button("■  STOP",RED,Color.WHITE);stop.setContentDescription("Stop de proef");
        stop.setOnClickListener(v->{abort("De proef is gestopt.");Controls.halt();});
        stop.setOnTouchListener((v,e)->{if(e.getActionMasked()==MotionEvent.ACTION_DOWN)v.performClick();return true;});
        LinearLayout.LayoutParams left=new LinearLayout.LayoutParams(0,dp(compact?48:60),1);
        left.rightMargin=dp(10);row.addView(start,left);
        row.addView(stop,new LinearLayout.LayoutParams(0,dp(compact?48:60),1));
        page.addView(row);
        update();setContentView(page);
    }
    @Override public void onResume(){super.onResume();ready=true;}
    @Override public void onPause(){
        ready=false;abort("Gestopt bij het verlaten van de proef.");
        if(Controls.instance==null || Controls.instance.mode!=Controls.LISTEN)Controls.halt();
        super.onPause();
    }
    @Override public void onWindowFocusChanged(boolean focused){
        super.onWindowFocusChanged(focused);
        if(!focused){abort("Gestopt omdat het oefenscherm niet meer vooraan staat.");return;}
        if(pending)timer.postDelayed(()->{if(pending)begin(initialLive);},350);
    }
    private boolean visible(View v){
        Rect clip=new Rect();
        return v.isAttachedToWindow()&&v.isShown()&&v.getGlobalVisibleRect(clip)
            &&clip.width()>=dp(44)&&clip.height()>=dp(44);
    }
    boolean inFront(){
        return ready&&!isFinishing()&&!isDestroyed()&&hasWindowFocus()
            &&visible(stop)&&visible(probe)&&visible(pad)&&pad.getHeight()>=dp(60)
            &&getSystemService(PowerManager.class).isInteractive()
            &&!getSystemService(KeyguardManager.class).isKeyguardLocked();
    }
    private void begin(boolean live){
        if(trial.running())return;
        pending=false;detail="";
        if(!inFront()){detail="Houd je telefoon rechtop en zorg dat het hele oefenscherm zichtbaar is.";update();return;}
        if(Controls.busy()){detail="Tik eerst op STOP om je andere reeks af te sluiten.";update();return;}
        press=null;pad.reset();token=trial.begin(live);update();
        if(live){
            service=Controls.instance;
            if(service==null||!service.startTrial(this)){
                abort("De balk met STOP of het oefenvenster is niet beschikbaar.");
            }
        }else{
            // Local-only mode invokes our own views. It does not send system gestures.
            long t=token;
            timer.postDelayed(()->localStep(t,0),Moves.ARM_MS);
        }
    }
    private void localStep(long t,int step){
        if(!trial.current(t)||trial.live())return;
        if(!inFront()||Controls.instance!=null){abort("De proef is onderbroken.");return;}
        Trial.Step receipt=prepare(step);
        if(receipt==null){abort("De proef is onderbroken.");return;}
        Runnable sent=()->dispatched(receipt,()->{
            if(trial.current(t))timer.postDelayed(()->localStep(t,step+1),Moves.DELAY_MS);
        });
        if(step==0){
            press=receipt;probe.setPressed(true);probe.performClick();
            timer.postDelayed(()->{probe.setPressed(false);sent.run();},160);
        }else{
            pad.demo(receipt,sent);
        }
    }
    Trial.Step prepare(int position){
        if(!inFront())return null;
        Trial.Step receipt=trial.arm(token,position);
        if(receipt!=null){press=null;pad.reset();update();}
        return receipt;
    }
    // Neither the Android callback nor the local animation counts as a touch.
    // Only advance after both the dispatch and its corresponding view event.
    void dispatched(Trial.Step receipt,Runnable next){
        if(!trial.waiting(receipt))return;
        if(!inFront()){abort("Het oefenscherm is niet meer vooraan.");return;}
        if(trial.dispatched(receipt,next)){
            timer.postDelayed(()->{
                if(trial.expire(receipt)){
                    detail="Tik op Opnieuw en laat de app zelf tikken en vegen.";
                    abort(detail);
                }
            },Trial.RECEIPT_MS);
        }
        update();
    }
    void abort(String reason){
        if(pending)trial.begin(initialLive);
        pending=false;timer.removeCallbacksAndMessages(null);
        Controls active=service;service=null;press=null;
        if(trial.running()){
            trial.stop();detail=reason;
        }
        probe.setPressed(false);pad.reset();update();
        if(active!=null)active.endTrial(this);
    }
    void settled(boolean done,String reason){
        service=null;press=null;timer.removeCallbacksAndMessages(null);
        if(trial.running()){
            trial.stop();detail=done||reason==null?"De reeks is gestopt.":reason;
        }
        pad.reset();update();
    }
    /** The exercise must never touch a toolbar, another window or a different app. */
    boolean covers(boolean tap,int x,int y,int u,int v){
        if(!trial.running()||!trial.live()||!inFront())return false;
        View target=tap?probe:pad;
        int[] loc=new int[2];target.getLocationOnScreen(loc);
        Rect b=new Rect(loc[0],loc[1],loc[0]+target.getWidth(),loc[1]+target.getHeight());
        b.inset(dp(3),dp(3));
        return b.contains(x,y)&&b.contains(u,v);
    }
    Rect swipeBounds(){
        int[] loc=new int[2];pad.getLocationOnScreen(loc);
        return new Rect(loc[0],loc[1],loc[0]+pad.getWidth(),loc[1]+pad.getHeight());
    }
    final class SwipeArea extends View {
        final Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG);
        float startX,startY,track=-1;
        Trial.Step touch;
        boolean tracking;
        SwipeArea(){super(Practice.this);setClickable(true);}
        void reset(){tracking=false;touch=null;track=-1;invalidate();}
        @Override public boolean onTouchEvent(MotionEvent e){
            float y=e.getY();
            switch(e.getActionMasked()){
                case MotionEvent.ACTION_DOWN:
                    touch=trial.active();tracking=true;startX=e.getX();startY=y;track=y;break;
                case MotionEvent.ACTION_MOVE:if(tracking)track=y;break;
                case MotionEvent.ACTION_UP:
                    if(tracking && !pending && (trial.running()?startY-y:Math.hypot(e.getX()-startX,y-startY))>=dp(24)){
                        trial.observed(touch,false);update();
                    }
                    reset();break;
                case MotionEvent.ACTION_POINTER_DOWN:case MotionEvent.ACTION_CANCEL:reset();break;
            }
            invalidate();return true;
        }
        void demo(Trial.Step receipt,Runnable sent){
            final long down=SystemClock.uptimeMillis();
            for(int i=0;i<=12;i++){
                final int k=i;
                timer.postDelayed(()->{
                    if(!trial.waiting(receipt)||trial.live())return;
                    if(!inFront()||Controls.instance!=null){abort("De proef is onderbroken.");return;}
                    MotionEvent event=MotionEvent.obtain(down,SystemClock.uptimeMillis(),
                        k==0?MotionEvent.ACTION_DOWN:k==12?MotionEvent.ACTION_UP:MotionEvent.ACTION_MOVE,
                        getWidth()*.5f,getHeight()*(.75f-k/24f),0);
                    try{dispatchTouchEvent(event);}finally{event.recycle();}
                    if(k==12)sent.run();
                },Moves.SWIPE_MS*k/12);
            }
        }
        @Override protected void onDraw(Canvas c){
            super.onDraw(c);
            float x=getWidth()/2f,top=getHeight()*.25f,bottom=getHeight()*.75f;
            float a=Math.min(dp(16),getHeight()*.11f);
            paint.setColor(0xff81b1c8);paint.setStrokeCap(Paint.Cap.ROUND);paint.setStrokeWidth(dp(3));
            c.drawLine(x,bottom,x,top,paint);c.drawLine(x-a,top+a,x,top,paint);c.drawLine(x+a,top+a,x,top,paint);
            if(track>=0){paint.setColor(MINT);c.drawCircle(x,track,dp(13),paint);}
        }
    }
}
