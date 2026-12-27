package nl.lokaal.aiknop;

import android.app.KeyguardManager;
import android.graphics.*;
import android.os.*;
import android.view.accessibility.AccessibilityNodeInfo;
import android.widget.*;
import java.io.ByteArrayOutputStream;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.zip.CRC32;
import org.json.*;

/**
 * Detached Android controls. The app switch and the note are fixtures,
 * not intents. Only the private empty EditText can receive the action.
 * The source cards are rendered to pixels. Never use an IME or clipboard.
 */
final class DraftTrial implements DeviceCheck.Exercise {
    private static final String[] NAMES={"Koraal","Vonk","Matinée","Roos","Café","Bos","Ideeën","Water",
            "Azië","Dauw","Mozaïek","Zon","Sneeuw","Thee","Zee","Citroen"};
    private static final String[] QUANTITY={"minuten","bladzijden","bezoekers","onderdelen","plaatsen","punten"};
    private static final String[] SEP={" "," - "," / "};
    private static final String[] TYPES={"nav","app","compose","write"};
    private static final String[] LABELS={"Overzicht","Notities","Nieuwe notitie","Leeg tekstveld"};
    private final Main owner;
    private final DeviceCheck host;
    private final Handler ui=new Handler(Looper.getMainLooper());
    private final long started=now();
    private final RunTiming timing=new RunTiming(started);
    private final Random random=new Random();
    private final int theme=random.nextInt(QUANTITY.length),sep=random.nextInt(SEP.length);
    private final boolean high=random.nextBoolean();
    private final int[] names=new int[4],numbers=new int[4];
    private final int edition=100+random.nextInt(900);
    private final String app="Gids "+edition;
    private final String expected;
    private final Live.Run run;
    private final EditText editor;
    private boolean shared,closed,success;
    private int state,models,turns;
    private String previous="";
    private static long now(){return SystemClock.elapsedRealtime();}
    DraftTrial(Main owner,DeviceCheck host){
        this.owner=owner;this.host=host;
        editor=new EditText(owner);
        editor.setShowSoftInputOnFocus(false);
        Set<Integer> ids=new HashSet<>(),values=new HashSet<>();
        int best=0;
        for(int i=0;i<names.length;i++){
            do{names[i]=random.nextInt(NAMES.length);}while(!ids.add(names[i]));
            do{numbers[i]=10+random.nextInt(270);}while(!values.add(numbers[i]));
            if(high?numbers[i]>numbers[best]:numbers[i]<numbers[best])best=i;
        }
        expected=NAMES[names[best]]+SEP[sep]+numbers[best];
        String format=sep==0?"één spatie":sep==1?"spatie, koppelteken, spatie":"spatie, schuine streep, spatie";
        String goal="Open Overzicht in "+app+". Lees de vier rijen. Kies de rij met de "+
           (high?"meeste ":"minste ")+QUANTITY[theme]+". Maak in Notities een nieuwe notitie. "+
           "Schrijf in het tekstvak alleen de naam en het getal uit die rij, gescheiden door "+format+
           ". Neem accenten en hoofdletters over. Laat de nieuwe notitie open.";
        run=new Live.Run(goal,false,true,started,true);
    }
    private boolean valid(){
        return !closed&&host.exercising()&&!owner.isFinishing()&&!owner.isDestroyed()&&
               now()-started<77000&&!editor.isAttachedToWindow()&&!Controls.busy()&&ModelLink.testActive()&&
               (!shared||ModelLink.ownsTrial(run.id));
    }
    public void start(){
        BatteryManager b=owner.getSystemService(BatteryManager.class);
        PowerManager p=owner.getSystemService(PowerManager.class);
        KeyguardManager k=owner.getSystemService(KeyguardManager.class);
        int level=b==null?-1:b.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY);
        int heat=p==null?0:p.getCurrentThermalStatus();
        boolean charging=b!=null&&b.isCharging();
        int screen=p==null||!p.isInteractive()?0:k!=null&&k.isKeyguardLocked()?1:2;
        if(!host.exerciseLine("draft",theme,high?1:0,sep,edition,screen,
                level>=0&&level<=100?level:101,charging?1:0,heat)){host.close("io");return;}
        if(heat>=PowerManager.THERMAL_STATUS_SEVERE||!charging&&level>=0&&level<18){host.close("power");return;}
        for(int i=0;i<4;i++)if(!host.exerciseLine("entry",names[i],numbers[i])){host.close("io");return;}
        ui.postDelayed(()->{if(!closed)host.close("timeout");},77000);
        observe();
    }
    private Frames draw(int here)throws Exception{
        Bitmap image=Bitmap.createBitmap(800,760,Bitmap.Config.ARGB_8888);
        try{
            Canvas c=new Canvas(image);
            c.drawColor(0xff101829);
            Paint pen=new Paint(Paint.ANTI_ALIAS_FLAG);
            pen.setColor(0xff8affdb);pen.setTextSize(48);
            c.drawText(here<2?app:"Notities",42,78,pen);
            pen.setTextSize(38);pen.setColor(0xfff2f7ff);
            if(here==1){
                c.drawText("Naam",42,165,pen);c.drawText(QUANTITY[theme],425,165,pen);
                pen.setTextSize(52);
                for(int i=0;i<4;i++){
                    c.drawText(NAMES[names[i]],42,260+100*i,pen);
                    c.drawText(Integer.toString(numbers[i]),425,260+100*i,pen);
                }
                pen.setTextSize(38);
            }
            c.drawText(LABELS[here],42,708,pen);
            ByteArrayOutputStream out=new ByteArrayOutputStream();
            if(!image.compress(Bitmap.CompressFormat.JPEG,90,out)||out.size()>MediaPlan.MAX_BYTES)throw new IllegalStateException();
            Frames f=new Frames();f.images.add(out.toByteArray());return f;
        }finally{image.recycle();}
    }
    private void observe(){
        if(!valid()||!ModelLink.trialReady()){host.close("stop");return;}
        if(turns>=10||state>3){host.close("limit");return;}
        Frames frames=null;
        try{
            int here=state;
            timing.enter(RunTiming.IMAGE,now());
            frames=draw(here);
            Live.Choice item=new Live.Choice(TYPES[here],LABELS[here],LABELS[here]);
            JSONObject data=new JSONObject().put("goal",run.goal).put("apps",new JSONArray().put(app).put("Notities"))
                .put("current",here<2?0:1).put("mode","assist").put("vision",true).put("last",previous)
                .put("options",new JSONArray().put(new JSONObject().put("type",item.type).put("label",item.label)))
                .put("task",true).put("fastView",true).put("draftRoute",1);
            if(!run.begin(run.tag(),now())){host.close("invalid");return;}
            if(!shared){ModelLink.signal(0,0,RunSignals.LAB);shared=true;}
            ModelLink.signal(now()-started,0,RunSignals.READ);
            int tick=run.tick;
            long sent=now();
            timing.enter(RunTiming.DECISION,sent);
            ModelLink.decide(data,frames,run.id,tick,(d,error)->{
                if(closed)return;
                try{
                    long ms=now()-sent;
                    timing.enter(RunTiming.CORE,now());
                    if(!valid()||!ModelLink.trialReady()||d==null||error!=null||state!=here||
                       !run.receive(run.tag(),run.id,tick,now())){host.close("stale");return;}
                    turns++;
                    if(!d.local)models++;
                    if(!d.allowed(run.goal,Collections.singletonList(item),false,true)){host.close("invalid");return;}
                    int kind="choose".equals(d.action)?1:"wait".equals(d.action)?0:2;
                    if(!host.exerciseLine("do",tick,here,kind,d.local?1:0,d.reached,d.total,ms)){host.close("io");return;}
                    if(kind==2){host.close("incomplete");return;}
                    if(kind==0){previous="Wacht op de app";ui.postDelayed(this::observe,100);return;}
                    if(!run.reserve(run.tag(),now(),"draft"+here,item)){host.close("limit");return;}
                    timing.enter(RunTiming.APP,now());
                    if(here==3){write(d.value);return;}
                    Button b=new Button(owner);
                    b.setSoundEffectsEnabled(false);b.setHapticFeedbackEnabled(false);
                    b.setText(item.label);b.setOnClickListener(v->{if(valid()&&state==here)state++;});
                    if(!b.performClick()||state!=here+1){host.close("motion");return;}
                    ModelLink.signal(now()-started,0,here==1?RunSignals.OPEN:RunSignals.TOUCH);
                    previous=here==1?"App geopend via het gekozen starticoon.":"Tik op ‘"+item.label+"’";
                    run.progressed(now());ui.post(this::observe);
                }catch(Exception e){host.close("invalid");}
            });
        }catch(Exception e){host.close("invalid");}
        finally{if(frames!=null)frames.clear();}
    }
    private void write(String value){
        if(!valid()||state!=3||editor.length()!=0){host.close("stop");return;}
        Bundle args=new Bundle();
        args.putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE,value);
        long before=SystemClock.elapsedRealtimeNanos();
        boolean ok=editor.performAccessibilityAction(AccessibilityNodeInfo.ACTION_SET_TEXT,args);
        long us=(SystemClock.elapsedRealtimeNanos()-before)/1000;
        if(!ok){host.close("motion");return;}
        state++;run.progressed(now());
        ModelLink.signal(now()-started,0,RunSignals.TYPE);
        boolean matched=value.contentEquals(editor.getText());
        ui.postDelayed(()->{
            if(!valid()||state!=4){host.close("stop");return;}
            String result=editor.getText().toString();
            CRC32 crc=new CRC32();crc.update(result.getBytes(StandardCharsets.UTF_8));
            long sum=crc.getValue();
            boolean same=matched&&result.equals(value);
            success=same&&expected.equals(result);
            if(!host.exerciseLine("readback",same?1:0,result.length(),sum>>>16,sum&65535,us)){
                success=false;host.close("io");return;
            }
            host.close(success?"verified":"failed");
        },60);
    }
    public void close(){
        if(closed)return;
        closed=true;ui.removeCallbacksAndMessages(null);run.stop();
        if(shared&&ModelLink.ownsTrial(run.id)){
            long end=now();
            ModelLink.signal(end-started,0,success?RunSignals.ARRIVED:RunSignals.UNFINISHED);
            ModelLink.measure(success?"proef-gelukt":"proef-gestopt",state,end-started,models,turns,timing.values(end));
        }
    }
}
