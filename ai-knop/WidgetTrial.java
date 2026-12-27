package nl.lokaal.aiknop;

import android.app.KeyguardManager;
import android.os.*;
import android.view.View;
import android.widget.*;
import java.util.*;
import org.json.*;

/** Test only our own unattached Android buttons and label. No windows,
 * accessibility actions, external intents, user data or coordinate taps. */
final class WidgetTrial implements DeviceCheck.Exercise {
    private static final String[] NAMES={"Menu","Overzicht","Ontdekken","Bibliotheek","Verkennen",
        "Kaart","Collecties","Informatie","Bekijk alles","Help","Meer opties","Eén scherm terug"};
    private static final String[] WORDS={"Taal","Thema","Weergave"};
    private static final int MORE=10,BACK=11,WAIT=12;
    private static long now(){return SystemClock.elapsedRealtime();}
    private final Main owner;
    private final DeviceCheck host;
    private final Handler ui=new Handler(Looper.getMainLooper());
    private final Random rand=new Random();
    private final int[] route={rand.nextInt(3),3+rand.nextInt(3),6+rand.nextInt(3)};
    private final int answer=rand.nextInt(3),detour=rand.nextInt(3),edition=100+rand.nextInt(900);
    private final String app="Atlas "+edition;
    private final LinearLayout root;
    private final long start=now();
    private final RunTiming timing=new RunTiming(start);
    private final Live.Run run;
    private int state,actions,turns,models;
    private boolean closed,shared,success;
    private String previous="";

    WidgetTrial(Main owner,DeviceCheck host){
        this.owner=owner;this.host=host;
        root=new LinearLayout(owner);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setId(View.generateViewId());
        String goal="Welke rubriek staat in "+app+" bij ‘"+NAMES[route[0]]+"’ onder ‘"+NAMES[route[1]]+
             "’ bij ‘"+NAMES[route[2]]+"’? Is het Taal, Thema of Weergave? "+
             "Kijk zo nodig bij meer opties. Geef de naam in één woord.";
        run=new Live.Run(goal,false,false,start,true);
    }
    private boolean valid(){
        return !closed&&host.exercising()&&!owner.isFinishing()&&!owner.isDestroyed()&&
            !root.isAttachedToWindow()&&now()-start<78000&&ModelLink.testActive()&&
            (!shared||ModelLink.ownsTrial(run.id))&&!Controls.busy();
    }
    public void start(){
        BatteryManager b=owner.getSystemService(BatteryManager.class);
        PowerManager p=owner.getSystemService(PowerManager.class);
        KeyguardManager k=owner.getSystemService(KeyguardManager.class);
        int level=b==null?-1:b.getIntProperty(BatteryManager.BATTERY_PROPERTY_CAPACITY);
        int heat=p==null?0:p.getCurrentThermalStatus();
        boolean charging=b!=null&&b.isCharging();
        int screen=p==null||!p.isInteractive()?0:k!=null&&k.isKeyguardLocked()?1:2;
        if(!host.exerciseLine("route",route[0],route[1],route[2],answer,detour,screen,
               level>=0&&level<=100?level:101,charging?1:0,heat,edition)){host.close("io");return;}
        if(heat>=PowerManager.THERMAL_STATUS_SEVERE||!charging&&level>=0&&level<18){host.close("power");return;}
        ui.postDelayed(()->{if(!closed)host.close("timeout");},78000);
        observe();
    }
    // A wrong menu leads to a dead end. Only a fresh Back choice can repair it.
    private void clicked(int id){
        if(!valid())return;
        if(state>=5){if(id==BACK)state-=5;return;}
        int depth=state==4?detour:state;
        if(id==BACK)state=state==4?detour:depth-1;
        else if(id==MORE)state=4;
        else if(depth<3&&route[depth]==id)state=depth+1;
        else state+=5;
    }
    private void observe(){
        if(!valid()||!ModelLink.trialReady()){host.close("stop");return;}
        if(turns>=12){host.close("limit");return;}
        try{
            int here=state;
            root.removeAllViews();
            List<Integer> ids=new ArrayList<>();
            List<Live.Choice> rows=new ArrayList<>();
            JSONArray opts=new JSONArray();
            TextView word=new TextView(owner);
            if(here==3){word.setText(WORDS[answer]);root.addView(word);}
            if(here<3||here==4){
                if(detour!=0&&here==detour)ids.add(MORE);
                else{
                    int base=3*(here==4?detour:here);
                    for(int i=base;i<base+3;i++)ids.add(i);
                }
                ids.add(9);
                Collections.shuffle(ids,rand);
            }
            if(here!=0)ids.add(BACK);
            for(int id:ids){
                Button button=new Button(owner);
                button.setSoundEffectsEnabled(false);button.setHapticFeedbackEnabled(false);
                button.setText(NAMES[id]);button.setOnClickListener(v->clicked(id));root.addView(button);
                String label=button.getText().toString(),type=id==BACK?"back":"nav";
                rows.add(new Live.Choice(type,label,label));
                opts.put(new JSONObject().put("type",type).put("label",label));
            }
            JSONObject data=new JSONObject().put("goal",run.goal).put("apps",new JSONArray().put(app))
                .put("current",0).put("mode","assist").put("vision",false).put("last",previous)
                .put("options",opts).put("task",true).put("instant",true);
            if(here==3)data.put("seen",new JSONArray().put(word.getText().toString()));
            // The token identifies this one synthetic root across reordering.
            else if(here<5){
                data.put("lookaheadWindow",root.getId());
                // Reproduce the app reader's dual button/visible-label
                // observation without consulting the configured route.
                for(int i=0;i<rows.size();i++){
                    String label=rows.get(i).label;
                    if(run.targets.includes(label)){
                        data.put("seen",new JSONArray().put(label));
                        data.put("navEcho",i+1);
                    }
                }
            }
            if(!run.begin(run.tag(),now())){host.close("invalid");return;}
            if(!shared){ModelLink.signal(0,0,RunSignals.LAB);shared=true;}
            ModelLink.signal(now()-start,0,RunSignals.READ);
            int tick=run.tick;
            long sent=now();
            timing.enter(RunTiming.DECISION,sent);
            ModelLink.decide(data,null,run.id,tick,(d,error)->{
                if(closed)return;
                long ms=now()-sent;
                timing.enter(RunTiming.CORE,now());
                if(!valid()||!ModelLink.trialReady()||d==null||error!=null||state!=here||
                   !run.receive(run.tag(),run.id,tick,now())){host.close("stale");return;}
                turns++;
                if(!d.local)models++;
                if(!d.allowed(run.goal,rows,false,false)){host.close("invalid");return;}
                if("done".equals(d.action)){
                    int result=0;
                    for(int i=0;i<WORDS.length;i++)if(WORDS[i].equalsIgnoreCase(d.text.trim().replaceFirst("[.]$","")))result=i+1;
                    int read=Arrays.asList(WORDS).indexOf(word.getText().toString())+1;
                    success=here==3&&read==answer+1&&result==read&&!d.local&&d.total>0&&d.reached==d.total;
                    if(!host.exerciseLine("finish",tick,here,result,read,d.local?1:0,d.reached,d.total,ms)){
                        success=false;host.close("io");return;
                    }
                    host.close(success?"verified":"failed");return;
                }
                int id=WAIT;
                if("choose".equals(d.action)){
                    int i=d.index-1;
                    id=ids.get(i);
                    View item=root.getChildAt(i+(here==3?1:0));
                    if(!(item instanceof Button)||item.getParent()!=root||
                       !NAMES[id].contentEquals(((Button)item).getText())||!item.isEnabled()||
                       !run.reserve(run.tag(),now(),"s"+here,rows.get(i))){host.close("incomplete");return;}
                    timing.enter(RunTiming.APP,now());
                    if(!valid()||!item.performClick()||state==here){host.close("motion");return;}
                    actions++;run.progressed(now());
                    ModelLink.signal(now()-start,0,id==BACK?RunSignals.BACK:RunSignals.TOUCH);
                    previous=id==BACK?NAMES[id]:"Tik op ‘"+NAMES[id]+"’";
                }else if("wait".equals(d.action))previous="Wacht op de app";
                else{host.close("incomplete");return;}
                if(!host.exerciseLine("press",tick,here,id,state,d.local?1:0,d.verified?1:0,ms)){
                    host.close("io");return;
                }
                ui.postDelayed(this::observe,id==WAIT?100:0);
            });
        }catch(Exception e){host.close("invalid");}
    }
    public void close(){
        if(closed)return;
        closed=true;ui.removeCallbacksAndMessages(null);run.stop();
        if(shared&&ModelLink.ownsTrial(run.id)){
            long end=now();
            ModelLink.signal(end-start,0,success?RunSignals.ARRIVED:RunSignals.UNFINISHED);
            ModelLink.measure(success?"proef-gelukt":"proef-gestopt",actions,end-start,models,turns,timing.values(end));
        }
    }
}
