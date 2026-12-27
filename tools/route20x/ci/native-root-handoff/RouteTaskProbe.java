package nl.lokaal.aiknop;

import android.os.*;
import android.view.accessibility.AccessibilityNodeInfo;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import org.json.JSONObject;

/** Disposable CI emulator only. Four fixed literal read intents. The actual composer,
 * approval, agent, event, scanner, link, result and STOP code stay in use.
 * No general task input, screenshots, gestures or fixture oracle. */
public final class RouteTaskProbe extends Controls {
    private static final String APP="nl.routeproef.atlas";
    private static String goal(String variant){
        if("single".equals(variant))return "Lees op dit scherm de waarden bij ‘Versie’ en ‘Aantal’.";
        if("mixed".equals(variant))return "Wat staat er bij ‘Versie’ en ‘Aantal’ op dit scherm?";
        if("give".equals(variant))return "Geef op dit scherm de waarden bij ‘Versie’ en ‘Aantal’.";
        return "Wat staat er op dit scherm bij ‘Versie’ en ‘Aantal’?"; 
    }
    private final Handler probe=new Handler(Looper.getMainLooper());
    private boolean accepted,running,linked,stopIssued,lateResult,admissionRootFault;
    private String nonce="",variant="";
    private long start,stopAt,stopEpoch;
    private final Runnable tick=new Runnable(){
        public void run(){
            if(closing)return;
            try{
                if(!linked&&ModelLink.live()){
                    write("task-linked.json",new JSONObject().put("linked",true));
                    linked=true;
                }
                if(linked&&!accepted)readRequest();
            }catch(Exception e){android.util.Log.e("RouteTaskProbe","fixture protocol failure",e);disableSelf();return;}
            probe.postDelayed(this,40);
        }
    };
    @Override protected void onServiceConnected(){
        if(!"nl.routeproef.agent".equals(getPackageName())||Build.VERSION.SDK_INT!=35||
            !("ranchu".equals(Build.HARDWARE)||"goldfish".equals(Build.HARDWARE))||
            !Build.PRODUCT.startsWith("sdk")){
            disableSelf();return;
        }
        super.onServiceConnected();
        if(closing||root==null){disableSelf();return;}
        try{write("task-ready.json",new JSONObject().put("ready",true));}
        catch(Exception e){disableSelf();return;}
        probe.post(tick);
    }
    // Temporary emulator-only missing-root injection at the unchanged
    // mandatory private start. No substitute root or fixture answer.
    void armAdmissionRootFault(){
        if(running&&"root_fault".equals(variant))admissionRootFault=true;
    }
    @Override AccessibilityNodeInfo window(boolean pin,String expected,boolean allowKeyboard){
        if(admissionRootFault&&pin&&expected==null&&allowKeyboard){
            admissionRootFault=false;
            TaskWireAudit.note("admission_root_fault",1,0,0);
            return null;
        }
        if(expected!=null&&!APP.equals(expected))return null;
        return super.window(pin,APP,allowKeyboard);
    }
    private void readRequest() throws Exception{
        File file=new File(getFilesDir(),"task-request.json");
        if(!file.isFile())return;
        if(file.length()>160||file.length()<10){file.delete();throw new IOException();}
        JSONObject req=new JSONObject(new String(Files.readAllBytes(file.toPath()),StandardCharsets.UTF_8));
        if(!file.delete())throw new IOException();
        String n=req.getString("nonce"),v=req.getString("variant");
        if(req.length()!=2||!n.matches("[a-f0-9]{32}")||!v.matches("single|linked|mixed|give|unlinked|privacy|missing|duplicate|stop|root_fault"))throw new IOException();
        nonce=n;variant=v;accepted=running=true;
        start=SystemClock.elapsedRealtimeNanos();
        if(!ModelLink.live()||!stopReady()||mode!=IDLE||!direct()||!allApps()||autoImage()||LiveImage.available(this)||
            window(true,APP,true)==null){complete("precondition",false,null,null,0);return;}
        // Exercise the real composer; setText models a pretyped test input,
        // not actual keyboard typing time or an approval bypass.
        open(true);
        if(!running)return;
        if(mode!=WRITE||input==null||!APP.equals(targetPackage)||!stopReady()){
            complete("composer_unavailable",false,null,null,0);return;
        }
        input.setText(goal(variant));
        start=SystemClock.elapsedRealtimeNanos();
        TaskWireAudit.begin(start);
        read();
        if("stop".equals(variant)){
            probe.postDelayed(()->{
                if(!running)return;
                stopEpoch=gate.epoch();stopAt=SystemClock.elapsedRealtimeNanos();stopIssued=true;
                TaskWireAudit.stopPressed(stopAt);
                // The actual STOP view's click listener, not a fake flag.
                if(!stopReady()||!stop.performClick()){
                    complete("stop_unavailable",false,null,null,0);return;
                }
                probe.postDelayed(()->{
                    boolean stopped=stopIssued&&!lateResult&&gate.epoch()!=stopEpoch&&!live.active()&&mode==IDLE&&stopReady();
                    complete(stopped?"stopped":"stop_failed",false,null,null,0);
                },1100);
            },25);
        }
        probe.postDelayed(()->{
            if(!running)return;
            complete("timeout",false,null,null,0);
            cancel(null);
        },12000);
    }
    // Called after the real result view receives its text and becomes visible.
    void observedResult(String goal,String rendered,boolean ok,String basis,int turns){
        if(!running||!goal(variant).equals(goal))return;
        if("stop".equals(variant)){lateResult=true;return;}
        complete("result",ok,rendered,basis,turns);
    }
    @Override void hint(String value){
        super.hint(value);
        if(running&&!"stop".equals(variant)&&mode==IDLE&&value!=null&&!value.isEmpty())
            complete("hint",false,value,null,0);
    }
    private void complete(String status,boolean ok,String rendered,String basis,int turns){
        if(!running)return;
        running=false;
        try{
            write("task-result.json",new JSONObject().put("nonce",nonce).put("variant",variant)
                .put("status",status).put("ok",ok).put("rendered",rendered==null?JSONObject.NULL:rendered)
                .put("basis",basis==null?JSONObject.NULL:basis).put("agent_reported_turns",turns)
                .put("submission_to_observation_ns",SystemClock.elapsedRealtimeNanos()-start)
                .put("stop_invoked",stopIssued).put("late_result",lateResult)
                .put("stop_after_submission_ns",stopIssued?stopAt-start:0)
                .put("stop_ready",stopReady()).put("active",live.active())
                .put("actual_model_calls",0).put("physical_device",false));
        }catch(Exception e){android.util.Log.e("RouteTaskProbe","result write failure",e);}
        probe.postDelayed(()->{
            try{write("task-audit.json",TaskWireAudit.finish(nonce));}
            catch(Exception e){android.util.Log.e("RouteTaskProbe","wire audit write failure",e);}
        },1000);
    }
    private void write(String name,JSONObject data) throws Exception{
        File dst=new File(getFilesDir(),name),part=new File(getFilesDir(),name+".tmp");
        try(FileOutputStream out=new FileOutputStream(part)){out.write(data.toString().getBytes(StandardCharsets.UTF_8));}
        if(!part.renameTo(dst))throw new IOException();
    }
    @Override public void onDestroy(){probe.removeCallbacksAndMessages(null);super.onDestroy();}
}
