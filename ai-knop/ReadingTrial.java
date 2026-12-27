package nl.lokaal.aiknop;

import android.app.KeyguardManager;
import android.content.Context;
import android.graphics.*;
import android.os.*;
import android.view.View;
import android.widget.*;
import java.io.ByteArrayOutputStream;
import java.util.*;
import org.json.*;

/**
 * Device-only, detached ScrollView. Never reads a device screen, dispatches
 * gestures, changes apps, executes commands or consumes user-provided data.
 * Android renders the generated sheet into a private image and verifies
 * each scroll position. Only those generated pages go to the usual link.
 */
final class ReadingTrial implements DeviceCheck.Exercise {
    private static final int WIDTH=800,HEIGHT=840;
    private static final int[] INK={0xfff0f8ff,0xff121925};
    private static final int[] PAPER={0xff121925,0xfff4f8ff};
    private final Main owner;
    private final DeviceCheck host;
    private final Handler ui=new Handler(Looper.getMainLooper());
    private final ReadingPuzzle puzzle=new ReadingPuzzle(new Random());
    private final ScrollView sheet;
    private final long started=now();
    private final RunTiming timing=new RunTiming(started);
    private final Live.Run run=new Live.Run(puzzle.goal,false,true,started,true);
    private final int style=new Random().nextInt(2);
    private int page,visited,model,turns,confirmed;
    private boolean closed,shared,success,translated;
    private String previous="";
    private static long now(){return SystemClock.elapsedRealtime();}
    ReadingTrial(Main context,DeviceCheck host){
        owner=context;
        this.host=host;
        sheet=new ScrollView(owner);
        sheet.setPadding(0,0,0,0);
        sheet.setVerticalScrollBarEnabled(false);
        sheet.setOverScrollMode(View.OVER_SCROLL_NEVER);
        sheet.setSmoothScrollingEnabled(false);
        sheet.setBackgroundColor(PAPER[style]);
        View content=new View(owner){
            // ScrollView asks for the natural child height with an
            // UNSPECIFIED measure spec. A bare View otherwise has no rows.
            @Override protected void onMeasure(int widthSpec,int heightSpec){
                setMeasuredDimension(WIDTH,HEIGHT*puzzle.pages);
            }
            @Override protected void onDraw(Canvas canvas){
                for(int p=0;p<puzzle.pages;p++){
                    canvas.save();canvas.translate(0,p*HEIGHT);
                    drawPage(canvas,p);canvas.restore();
                }
            }
        };
        content.setWillNotDraw(false);
        sheet.addView(content,WIDTH,HEIGHT*puzzle.pages);
        sheet.measure(View.MeasureSpec.makeMeasureSpec(WIDTH,View.MeasureSpec.EXACTLY),
                      View.MeasureSpec.makeMeasureSpec(HEIGHT,View.MeasureSpec.EXACTLY));
        sheet.layout(0,0,WIDTH,HEIGHT);
    }
    private void label(Canvas canvas,String text,int x,int y,int width,int size){
        Paint pen=new Paint(Paint.ANTI_ALIAS_FLAG);
        pen.setTextSize(size);pen.setColor(INK[style]);
        float length=pen.measureText(text);
        if(length>width)pen.setTextSize(size*width/length);
        canvas.drawText(text,x,y,pen);
    }
    private void drawPage(Canvas canvas,int p){
        label(canvas,puzzle.titles[0]+"     "+(p+1)+" / "+puzzle.pages,38,78,720,45);
        int[] left={42,208,526};
        int[] width={135,280,250};
        for(int i=0;i<3;i++)label(canvas,i==0?"ID":puzzle.titles[i],left[i],172,width[i],27);
        Paint line=new Paint();line.setColor(style==0?0xff47898e:0xff367d86);
        for(int row=0;row<ReadingPuzzle.SIZE;row++){
            float y=202+row*153;
            canvas.drawRect(35,y,760,y+2,line);
            int[] values=puzzle.rows[p*ReadingPuzzle.SIZE+row];
            for(int i=0;i<3;i++)label(canvas,Integer.toString(values[i]),left[i],(int)y+94,width[i],49);
        }
    }
    private Frames render()throws Exception{
        if(sheet.isAttachedToWindow()||sheet.getScrollY()!=page*HEIGHT)throw new IllegalStateException();
        Bitmap image=Bitmap.createBitmap(WIDTH,HEIGHT,Bitmap.Config.ARGB_8888);
        try{
            // A detached view has no parent to translate the viewport for
            // scrollY. Verify the actual pixels before sending a page.
            Bitmap expected=Bitmap.createBitmap(WIDTH,HEIGHT,Bitmap.Config.ARGB_8888);
            try{
                expected.eraseColor(PAPER[style]);
                drawPage(new Canvas(expected),page);
                sheet.draw(new Canvas(image));
                translated=!image.sameAs(expected);
                if(translated){
                    image.eraseColor(PAPER[style]);
                    Canvas canvas=new Canvas(image);
                    canvas.translate(0,-sheet.getScrollY());
                    sheet.getChildAt(0).draw(canvas);
                    if(!image.sameAs(expected))throw new IllegalStateException("viewport");
                }
            }finally{expected.recycle();}
            ByteArrayOutputStream out=new ByteArrayOutputStream();
            if(!image.compress(Bitmap.CompressFormat.JPEG,88,out)||out.size()>MediaPlan.MAX_BYTES)throw new IllegalStateException();
            Frames frames=new Frames();
            frames.images.add(out.toByteArray());
            return frames;
        }finally{image.recycle();}
    }
    private boolean valid(){
        return !closed&&host.exercising()&&!owner.isFinishing()&&!owner.isDestroyed()&&
            !sheet.isAttachedToWindow()&&now()-started<81000&&ModelLink.testActive()&&
            (!shared||ModelLink.ownsTrial(run.id))&&!Controls.busy();
    }
    public void start(){
        BatteryManager battery=owner.getSystemService(BatteryManager.class);
        PowerManager power=owner.getSystemService(PowerManager.class);
        KeyguardManager keyguard=owner.getSystemService(KeyguardManager.class);
        int charge=battery==null?-1:battery.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY);
        int thermal=power==null?0:power.getCurrentThermalStatus();
        boolean charging=battery!=null&&battery.isCharging();
        int screen=power==null||!power.isInteractive()?0:keyguard!=null&&keyguard.isKeyguardLocked()?1:2;
        if(!host.exerciseLine("task",puzzle.topic,puzzle.limit,puzzle.rank,puzzle.maximum?1:0,
              puzzle.atLeast?1:0,puzzle.pages,style,screen,charge>=0&&charge<=100?charge:101,
              charging?1:0,thermal)){host.close("io");return;}
        if(sheet.getHeight()!=HEIGHT||sheet.getChildAt(0).getHeight()!=HEIGHT*puzzle.pages||
           sheet.getChildAt(0).getWidth()!=WIDTH||sheet.getChildAt(0).getTop()!=0||
           sheet.isAttachedToWindow()||sheet.getScrollY()!=0){host.close("bad_layout");return;}
        if(!host.exerciseLine("layout",sheet.getHeight(),sheet.getChildAt(0).getHeight(),puzzle.compact?1:0)){
            host.close("io");return;
        }
        if(thermal>=PowerManager.THERMAL_STATUS_SEVERE||!charging&&charge>=0&&charge<18){host.close("power");return;}
        for(int[] row:puzzle.rows)if(!host.exerciseLine("row",row[0],row[1],row[2])){host.close("io");return;}
        ui.postDelayed(()->{if(!closed)host.close("timeout");},81000);
        observe();
    }
    private void option(List<Live.Choice> rows,JSONArray options,String label)throws Exception{
        options.put(new JSONObject().put("type","scroll").put("label",label));
        rows.add(new Live.Choice("scroll",label,label));
    }
    private void observe(){
        if(!valid()||!ModelLink.trialReady()){host.close("stop");return;}
        if(turns>=puzzle.pages*2+3){host.close("limit");return;}
        List<Live.Choice> rows=new ArrayList<>();
        JSONArray options=new JSONArray();
        Frames frames=null;
        try{
            timing.enter(RunTiming.IMAGE,now());
            frames=render();visited|=1<<page;
            if(page+1<puzzle.pages)option(rows,options,"Omlaag");
            if(page>0)option(rows,options,"Omhoog");
            JSONObject data=new JSONObject().put("goal",run.goal).put("apps",new JSONArray().put("Proefgids"))
                .put("current",0).put("mode","assist").put("vision",true).put("last",previous)
                .put("options",options).put("task",true).put("fastView",true)
                .put("pageLane",previous.startsWith("Scroll ")?2:1);
            if(!run.begin(run.tag(),now())){host.close("invalid");return;}
            int tick=run.tick,here=page;
            if(!shared){ModelLink.signal(0,0,RunSignals.LAB);shared=true;}
            ModelLink.signal(now()-started,0,RunSignals.READ);
            timing.enter(RunTiming.DECISION,now());
            long sent=now();
            ModelLink.decide(data,frames,run.id,tick,(d,error)->{
                if(closed)return;
                try{
                    timing.enter(RunTiming.CORE,now());
                    if(!valid()||!ModelLink.trialReady()||d==null||error!=null||page!=here||
                       sheet.getScrollY()!=here*HEIGHT||!run.receive(run.tag(),run.id,tick,now())){
                        host.close("stale");return;
                    }
                    turns++;
                    if(!d.local)model++;
                    if(!d.allowed(run.goal,rows,false,true)){host.close("invalid");return;}
                    int kind="done".equals(d.action)?3:"wait".equals(d.action)?4:"ask".equals(d.action)?5:
                        !"choose".equals(d.action)?6:"Omlaag".equals(rows.get(d.index-1).label)?1:2;
                    if(!host.exerciseLine("turn",tick,page,kind,d.local?1:0,now()-sent,d.reached,d.total,translated?1:0)){host.close("io");return;}
                    if(kind==3){
                        int[] numbers=ReadingPuzzle.numbers(d.text);
                        boolean format=ReadingPuzzle.format(d.text);
                        success=!d.local&&visited==(1<<puzzle.pages)-1&&d.total>0&&d.reached==d.total&&
                            Arrays.equals(numbers,puzzle.answer)&&format;
                        if(numbers.length!=3)numbers=new int[3];
                        if(!host.exerciseLine("score",visited,numbers[0],numbers[1],numbers[2],format?1:0)){
                            success=false;host.close("io");return;
                        }
                        host.close(success?"verified":"failed");return;
                    }
                    if(kind==4){previous="Wacht op de app";ui.postDelayed(this::observe,125);return;}
                    if(kind>2||!run.reserve(run.tag(),now(),"p"+page,rows.get(d.index-1),true)){
                        host.close("incomplete");return;
                    }
                    int next=page+(kind==1?1:-1);
                    timing.enter(RunTiming.APP,now());
                    sheet.scrollTo(0,next*HEIGHT);
                    if(next<0||next>=puzzle.pages||sheet.getScrollY()!=next*HEIGHT){host.close("motion");return;}
                    if(!host.exerciseLine("moved",here,next,sheet.getScrollY())){host.close("io");return;}
                    ModelLink.signal(now()-started,0,RunSignals.SCROLL);
                    confirmed++;page=next;previous=kind==1?"Scroll omlaag":"Scroll omhoog";
                    run.progressed(now());
                    ui.post(this::observe);
                }catch(Exception e){host.close("invalid");}
            });
        }catch(Exception e){host.close("invalid");}
        finally{if(frames!=null)frames.clear();}
    }
    public void close(){
        if(closed)return;
        closed=true;ui.removeCallbacksAndMessages(null);run.stop();
        if(shared&&ModelLink.ownsTrial(run.id)){
            long end=now();
            ModelLink.signal(end-started,0,success?RunSignals.ARRIVED:RunSignals.UNFINISHED);
            ModelLink.measure(success?"proef-gelukt":"proef-gestopt",confirmed,end-started,model,turns,timing.values(end));
        }
    }
}
