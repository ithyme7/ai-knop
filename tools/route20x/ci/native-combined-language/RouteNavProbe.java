package nl.lokaal.aiknop;

import android.os.*;
import android.view.accessibility.AccessibilityNodeInfo;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import org.json.JSONObject;

/** Dedicated fixture agent, five fixed goals, 11 trials in one process. Only
 * actual native composer/approval/navigation/result controls are used.
 * Host journal independently verifies the destination and every action. */
public final class RouteNavProbe extends Controls {
    private static final String APP="nl.routeproef.atlas";
    private static final String LIBRARY="Open Routeproef Atlas, daarna navigeer naar Bibliotheek.";
    private static final String COLLECTIONS="Open Routeproef Atlas, daarna navigeer naar Collecties.";
    private static final String READ="Lees op dit scherm de waarden bij ‘Versie’ en ‘Aantal’.";
    private static final String QUESTION="Wat staat er op dit scherm bij ‘Versie’ en ‘Aantal’?";
    private static final String MIXED_QUESTION="Wat staat er bij ‘Versie’ en ‘Aantal’ op dit scherm?";
    private static final String[] GOALS={READ,LIBRARY,QUESTION,COLLECTIONS,QUESTION,COLLECTIONS,
        QUESTION,QUESTION,MIXED_QUESTION,COLLECTIONS,COLLECTIONS};
    private static final int STOP_TRIAL=7;
    private String currentGoal="";
    private boolean stopIssued,lateResult;
    private long stopAt,stopEpoch;
    private final Handler probe=new Handler(Looper.getMainLooper());
    private boolean running,linked,settling;
    private int trial;
    private String nonce="";
    private long start;
    private Runnable deadline;
    private final Runnable tick=new Runnable(){
        public void run(){
            if(closing)return;
            try{
                if(!linked&&ModelLink.live()){
                    write("nav-linked.json",new JSONObject().put("linked",true));linked=true;
                }
                if(linked&&!running&&!settling&&trial<GOALS.length)readRequest();
            }catch(Exception e){android.util.Log.e("RouteNavProbe","fixture protocol failure",e);disableSelf();return;}
            probe.postDelayed(this,40);
        }
    };
    @Override protected void onServiceConnected(){
        if(!"nl.routeproef.agent".equals(getPackageName())||Build.VERSION.SDK_INT!=35||
            !("ranchu".equals(Build.HARDWARE)||"goldfish".equals(Build.HARDWARE))||
            !Build.PRODUCT.startsWith("sdk")){
            disableSelf();return;
        }
        // Validate the literal goal against the actual 10.6 grammar. This
        // synthetic Entry is only a parser unit check, not an app grant.
        Phone.Entry grammarApp=new Phone.Entry("Routeproef Atlas","Routeproef Atlas",APP,
            "nl.routeproef.fixture.FixtureActivity");
        for(String goal:new String[]{LIBRARY,COLLECTIONS}){
            ReflexPath grammar=ReflexPath.compile(goal,grammarApp);
            if(!Live.multiStep(goal)||!DirectAccess.explicitStart(goal,grammarApp)||
                grammar==null||!(goal.equals(LIBRARY)?"Bibliotheek":"Collecties").equals(grammar.destination())){
                disableSelf();return;
            }
        }
        super.onServiceConnected();
        if(closing||root==null){disableSelf();return;}
        try{write("nav-ready.json",new JSONObject().put("ready",true));}
        catch(Exception e){disableSelf();return;}
        probe.post(tick);
    }
    @Override AccessibilityNodeInfo window(boolean pin,String expected,boolean allowKeyboard){
        if(expected!=null&&!APP.equals(expected))return null;
        return super.window(pin,APP,allowKeyboard);
    }
    private void readRequest() throws Exception{
        File file=new File(getFilesDir(),"nav-request.json");
        if(!file.isFile())return;
        if(file.length()>160||file.length()<10){file.delete();throw new IOException();}
        JSONObject req=new JSONObject(new String(Files.readAllBytes(file.toPath()),StandardCharsets.UTF_8));
        if(!file.delete())throw new IOException();
        String n=req.getString("nonce");
        if(req.length()!=2||!n.matches("[a-f0-9]{32}")||req.getInt("trial")!=trial+1)throw new IOException();
        nonce=n;trial++;currentGoal=GOALS[trial-1];
        stopIssued=lateResult=false;stopAt=stopEpoch=0;
        running=true;start=SystemClock.elapsedRealtimeNanos();
        if(!ModelLink.live()||!stopReady()||mode!=IDLE||!direct()||!allApps()||autoImage()||LiveImage.available(this)||
            window(true,APP,true)==null){complete("precondition",false,null,null,0);return;}
        open(true);
        if(!running)return;
        if(mode!=WRITE||input==null||!APP.equals(targetPackage)||!stopReady()){
            complete("composer_unavailable",false,null,null,0);return;
        }
        input.setText(currentGoal);
        start=SystemClock.elapsedRealtimeNanos();
        TaskWireAudit.begin(start);
        read();
        if(trial==STOP_TRIAL){
            final String thisNonce=nonce;
            probe.postDelayed(()->{
                if(!running||!nonce.equals(thisNonce))return;
                stopEpoch=gate.epoch();stopAt=SystemClock.elapsedRealtimeNanos();stopIssued=true;
                TaskWireAudit.stopPressed(stopAt);
                if(!stopReady()||!stop.performClick()){
                    complete("stop_unavailable",false,null,null,0);return;
                }
                probe.postDelayed(()->{
                    if(!running||!nonce.equals(thisNonce))return;
                    boolean stopped=stopIssued&&!lateResult&&gate.epoch()!=stopEpoch&&!live.active()&&mode==IDLE&&stopReady();
                    complete(stopped?"stopped":"stop_failed",false,null,null,0);
                },1100);
            },25);
        }
        // Install single deadline; do not let an old trial cancel a newer one.
        if(running){
            final String thisNonce=nonce;
            deadline=()->{if(running&&nonce.equals(thisNonce)){complete("timeout",false,null,null,0);cancel(null);}};
            probe.postDelayed(deadline,18000);
        }
    }
    void observedResult(String goal,String rendered,boolean ok,String basis,int turns){
        if(!running||!currentGoal.equals(goal))return;
        if(trial==STOP_TRIAL){lateResult=true;return;}
        complete("result",ok,rendered,basis,turns);
    }
    @Override void hint(String value){
        super.hint(value);
        if(running&&trial!=STOP_TRIAL&&mode==IDLE&&value!=null&&!value.isEmpty())complete("hint",false,value,null,0);
    }
    private void complete(String status,boolean ok,String rendered,String basis,int turns){
        if(!running)return;
        running=false;settling=true;
        if(deadline!=null){probe.removeCallbacks(deadline);deadline=null;}
        try{
            write("nav-result.json",new JSONObject().put("nonce",nonce).put("trial",trial)
                .put("status",status).put("ok",ok).put("rendered",rendered==null?JSONObject.NULL:rendered)
                .put("basis",basis==null?JSONObject.NULL:basis).put("agent_reported_turns",turns)
                .put("submission_to_observation_ns",SystemClock.elapsedRealtimeNanos()-start)
                .put("stop_invoked",stopIssued).put("late_result",lateResult)
                .put("stop_after_submission_ns",stopIssued?stopAt-start:0)
                .put("stop_ready",stopReady()).put("active",live.active()).put("mode_at_observation",mode)
                .put("actual_model_calls",0).put("physical_device",false));
        }catch(Exception e){android.util.Log.e("RouteNavProbe","result failed",e);}
        probe.postDelayed(()->{
            try{
                write("nav-audit.json",TaskWireAudit.finish(nonce));
                // Test operator cleanup, after the visible result and wire
                // have been observed. Never clear the learned route store.
                cancel(null);
                if(mode!=IDLE||live.active()||!stopReady())throw new IOException("not idle");
                write("nav-idle.json",new JSONObject().put("nonce",nonce).put("trial",trial).put("idle",true));
                settling=false;
            }catch(Exception e){android.util.Log.e("RouteNavProbe","audit failed",e);disableSelf();}
        },1000);
    }
    private void write(String name,JSONObject data) throws Exception{
        File dst=new File(getFilesDir(),name),part=new File(getFilesDir(),name+".tmp");
        try(FileOutputStream out=new FileOutputStream(part)){out.write(data.toString().getBytes(StandardCharsets.UTF_8));}
        if(!part.renameTo(dst))throw new IOException();
    }
    @Override public void onDestroy(){probe.removeCallbacksAndMessages(null);super.onDestroy();}
}
