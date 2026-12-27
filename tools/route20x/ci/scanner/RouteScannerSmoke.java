package nl.lokaal.aiknop;

import android.os.*;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import org.json.JSONObject;

/** Disposable emulator-only test seam. Runs pinned LiveScreen, not LiveAgent.
 * The only accepted external input is a private nonce + first/second phase.
 * No model, gesture, screenshot, arbitrary package or answer submission. */
public final class RouteScannerSmoke extends Controls {
    private static final String APP="nl.routeproef.atlas";
    private static final String GOAL="Lees op dit scherm de waarden bij ‘Versie’ en ‘Aantal’.";
    private final Handler probe=new Handler(Looper.getMainLooper());
    private LiveScreen initial;
    private ExactViewportRead.Request request;
    private Live.Run owner;
    private String nonce="",lane="general";
    private long epoch;
    private int windowId=-1;
    private boolean running;
    private final Runnable tick=new Runnable(){
        public void run(){
            if(closing)return;
            try{if(!running)readRequest();}catch(Exception failure){writeError("probe_input_error");}
            probe.postDelayed(this,80);
        }
    };
    @Override public void onCreate(){super.onCreate();android.util.Log.i("RouteScannerSmoke","service created");}
    @Override protected void onServiceConnected(){
        android.util.Log.i("RouteScannerSmoke","connected package="+getPackageName()+" hardware="+Build.HARDWARE+" product="+Build.PRODUCT+" api="+Build.VERSION.SDK_INT);
        if(!"nl.routeproef.scanner".equals(getPackageName())||Build.VERSION.SDK_INT!=35||
            !("ranchu".equals(Build.HARDWARE)||"goldfish".equals(Build.HARDWARE))||
            !Build.PRODUCT.startsWith("sdk")){
            android.util.Log.e("RouteScannerSmoke","emulator build guard refused");disableSelf();return;
        }
        super.onServiceConnected();
        if(closing||root==null){android.util.Log.e("RouteScannerSmoke","real Controls overlay unavailable");return;}
        // The real STOP overlay remains; all other entry controls are inert.
        for(android.view.View v:new android.view.View[]{first,second,mic,ribbon}){
            v.setOnClickListener(null);v.setOnLongClickListener(null);
        }
        try{write(new File(getFilesDir(),"scanner-ready.json"),new JSONObject().put("ready",true));}
        catch(Exception e){android.util.Log.e("RouteScannerSmoke","ready file failed",e);disableSelf();return;}
        probe.post(tick);
    }
    @Override public void onAccessibilityEvent(AccessibilityEvent e){
        // No autonomous inspection, planning, actions or model callbacks.
    }
    @Override AccessibilityNodeInfo window(boolean pin,String expected,boolean allowKeyboard){
        if(expected!=null&&!APP.equals(expected))return null;
        return super.window(pin,APP,allowKeyboard);
    }
    private void readRequest() throws Exception{
        File input=new File(getFilesDir(),"scan-request.json");
        if(!input.isFile())return;
        if(input.length()>256||input.length()<10){input.delete();throw new IOException();}
        byte[] raw=Files.readAllBytes(input.toPath());
        if(!input.delete())throw new IOException();
        JSONObject spec=new JSONObject(new String(raw,StandardCharsets.UTF_8));
        String n=spec.getString("nonce"),phase=spec.getString("phase"),requestedLane=spec.getString("lane");
        if(spec.length()!=3||!n.matches("[a-f0-9]{32}")||!("general".equals(requestedLane)||"local".equals(requestedLane))||
            !("first".equals(phase)||"second".equals(phase)))throw new IOException();
        if("first".equals(phase)){
            nonce=n;lane=requestedLane;initial=null;request=ExactViewportRead.parse(GOAL);
            owner=new Live.Run(GOAL,false,false,SystemClock.elapsedRealtime(),true);
            epoch=gate.epoch();windowId=-1;
            if(request==null||owner.reading||!owner.task||owner.scroll!=null){reply(phase,null,"goal_not_eligible",0);return;}
        }else if(!nonce.equals(n)||!lane.equals(requestedLane)||initial==null||owner==null||request==null||
            epoch!=gate.epoch()||windowId<0||targetId!=windowId){
            nonce=n;reply(phase,null,"no_matching_first_frame",0);return;
        }
        if(!stopReady()){reply(phase,null,"stop_not_ready",0);return;}
        boolean firstPhase="first".equals(phase);
        if(firstPhase){
            if(window(true,APP,true)==null){reply(phase,null,"fixture_not_foreground",0);return;}
            windowId=targetId;
        }else if(window(false,APP,true)==null){reply(phase,null,"fixture_window_changed",0);return;}
        Phone.Entry[] apps={new Phone.Entry("Routeproef Atlas","Routeproef Atlas",APP,
            "nl.routeproef.fixture.FixtureActivity")};
        if(!DirectAccess.ordinary(apps[0])){reply(phase,null,"fixture_not_ordinary",0);return;}
        long started=SystemClock.elapsedRealtimeNanos();
        running=true;
        LiveScreen.Callback callback=(s,error)->{
            running=false;
            long elapsed=SystemClock.elapsedRealtimeNanos()-started;
            if(epoch!=gate.epoch()||!stopReady()||windowId!=targetId||window(false,APP,true)==null){
                reply(phase,null,"fixture_window_or_stop_changed",elapsed);return;
            }
            if(firstPhase)initial=s;
            reply(phase,s,error,elapsed);
        };
        if("local".equals(lane))LiveScreen.inspectExactOnly(this,apps,owner,!firstPhase,true,request,callback);
        else LiveScreen.inspect(this,apps,0,owner,false,"",true,true,0,!firstPhase,request,callback);
    }
    private void reply(String phase,LiveScreen s,String error,long elapsed){
        try{
            String answer="second".equals(phase)&&s!=null?s.confirmedExact(initial):null;
            org.json.JSONArray trace=new org.json.JSONArray();
            if(s!=null)for(long ns:s.phaseTrace)trace.put(ns);
            JSONObject result=new JSONObject().put("phase_ns",s==null?JSONObject.NULL:trace).put("nonce",nonce).put("phase",phase)
                .put("lane",lane).put("profile",s==null?JSONObject.NULL:s.profile())
                .put("available",s!=null&&s.exactAvailable()).put("unstable",s!=null&&s.exactUnstable)
                .put("answer",answer==null?JSONObject.NULL:answer)
                .put("error",error==null?JSONObject.NULL:error).put("scan_elapsed_ns",elapsed)
                .put("actual_model_calls",0).put("jarvis_task_runs",0).put("physical_device",false);
            write(new File(getFilesDir(),"scan-result.json"),result);
            if("second".equals(phase)){initial=null;request=null;owner=null;windowId=-1;}
        }catch(Exception e){writeError("probe_output_error");}
    }
    private void writeError(String error){
        running=false;initial=null;request=null;owner=null;windowId=-1;
        try{write(new File(getFilesDir(),"scan-result.json"),
            new JSONObject().put("nonce",nonce).put("error",error));}catch(Exception ignored){}
    }
    private void write(File target,JSONObject data) throws Exception{
        File part=new File(target.getParentFile(),target.getName()+".tmp");
        try(FileOutputStream out=new FileOutputStream(part)){
            out.write(data.toString().getBytes(StandardCharsets.UTF_8));
        }
        if(!part.renameTo(target))throw new IOException();
    }
    @Override public void onDestroy(){probe.removeCallbacksAndMessages(null);super.onDestroy();}
}
