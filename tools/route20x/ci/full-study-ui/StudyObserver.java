package nl.routeproef.observer;

import android.app.Activity;
import android.app.Instrumentation;
import android.app.UiAutomation;
import android.accessibilityservice.AccessibilityServiceInfo;
import android.os.Build;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.accessibility.AccessibilityWindowInfo;
import java.util.ArrayDeque;
import java.util.List;
import org.json.JSONObject;

/** Separate instrumentation package. Never reads app files, model content,
 * fixtures or arbitrary windows. Only actual AI-knop UI is selected.
 * Owned CI AVD only. This smoke does not submit a task. */
public final class StudyObserver extends Instrumentation {
    private static final String AGENT="nl.lokaal.aiknop";
    private static final String SAMPLE="Wat staat er op dit scherm bij ‘Versie’?";
    private UiAutomation ui;
    private boolean readyOnly;
    private int observedWindows,observedOverlays,observedAgentOverlays,observedNodes,observedMatches;
    private interface Match { boolean ok(AccessibilityNodeInfo node); }
    @Override public void onCreate(Bundle args){super.onCreate(args);readyOnly=args!=null&&"ready".equals(args.getString("mode"));start();}
    private static String text(CharSequence s){return s==null?"":s.toString();}
    private static boolean owner(AccessibilityNodeInfo n){return AGENT.equals(text(n.getPackageName()));}
    private static boolean editor(AccessibilityNodeInfo n){
        return "android.widget.EditText".equals(text(n.getClassName()))&&
            "Vraag of opdracht aan AI-knop".equals(text(n.getContentDescription()));
    }
    private static boolean idle(AccessibilityNodeInfo n){
        String t=text(n.getText());
        return n.isClickable()&&("Vraag AI".equals(t)||"AI".equals(t)||"Typ je opdracht…".equals(t));
    }
    private static boolean stop(AccessibilityNodeInfo n){
        String d=text(n.getContentDescription()),t=text(n.getText());
        return n.isClickable()&&("Stop alle acties".equals(d)||"Stop Live, alle tikken en swipes".equals(d)||
            "■ STOP".equals(t)||"Gestopt".equals(t));
    }
    private AccessibilityNodeInfo find(Match match){
        List<AccessibilityWindowInfo> windows=ui.getWindows();
        if(windows==null||windows.size()>32)return null;
        observedWindows=windows.size();observedOverlays=observedAgentOverlays=observedNodes=observedMatches=0;
        AccessibilityNodeInfo hit=null;
        int visited=0;
        for(AccessibilityWindowInfo w:windows){
            if(w==null||w.getType()!=AccessibilityWindowInfo.TYPE_ACCESSIBILITY_OVERLAY)continue;
            observedOverlays++;
            AccessibilityNodeInfo root=w.getRoot();
            if(root==null||!owner(root))continue;
            observedAgentOverlays++;
            ArrayDeque<AccessibilityNodeInfo> q=new ArrayDeque<>();q.add(root);
            while(!q.isEmpty()){
                AccessibilityNodeInfo n=q.removeFirst();
                observedNodes++;
                if(++visited>512||!owner(n))return null;
                if(n.isVisibleToUser()&&match.ok(n)){
                    observedMatches++;
                    if(hit!=null)return null;
                    hit=n;
                }
                int count=n.getChildCount();
                if(count<0||count>128||q.size()+count>512)return null;
                for(int i=0;i<count;i++){
                    AccessibilityNodeInfo child=n.getChild(i);
                    if(child!=null)q.add(child);
                }
            }
        }
        return hit;
    }
    private AccessibilityNodeInfo waitFor(Match match,long timeout){
        long end=SystemClock.elapsedRealtime()+timeout;
        do{
            AccessibilityNodeInfo n=find(match);
            if(n!=null)return n;
            SystemClock.sleep(40);
        }while(SystemClock.elapsedRealtime()<end);
        return null;
    }
    private static void require(boolean passed,String stage){
        if(!passed)throw new IllegalStateException(stage);
    }
    private static boolean click(AccessibilityNodeInfo n){
        return n!=null&&n.refresh()&&owner(n)&&n.isVisibleToUser()&&n.isEnabled()&&
            n.isClickable()&&n.performAction(AccessibilityNodeInfo.ACTION_CLICK);
    }
    @Override public void onStart(){
        JSONObject report=new JSONObject();Bundle result=new Bundle();String stage="guard";
        int code=Activity.RESULT_CANCELED;
        try{
            require("nl.routeproef.observer".equals(getTargetContext().getPackageName())&&Build.VERSION.SDK_INT==35&&
                ("ranchu".equals(Build.HARDWARE)||"goldfish".equals(Build.HARDWARE))&&
                Build.PRODUCT.startsWith("sdk"),stage);
            stage="connect";
            // Default UiAutomation would suppress the actual accessibility
            // service. The observer MUST leave it running.
            ui=getUiAutomation(UiAutomation.FLAG_DONT_SUPPRESS_ACCESSIBILITY_SERVICES);
            require(ui!=null,stage);
            AccessibilityServiceInfo info=ui.getServiceInfo();require(info!=null,stage);
            info.flags|=AccessibilityServiceInfo.FLAG_RETRIEVE_INTERACTIVE_WINDOWS;
            ui.setServiceInfo(info);
            stage="initial_overlay";
            require(waitFor(StudyObserver::stop,10000)!=null,stage);
            AccessibilityNodeInfo first=waitFor(StudyObserver::idle,5000);
            require(first!=null,stage);
            report.put("initial_overlay",true);
            if(readyOnly){report.put("ready_only",true);code=Activity.RESULT_OK;return;}
            stage="open_editor";long opened=SystemClock.elapsedRealtimeNanos();
            require(click(first),stage);
            AccessibilityNodeInfo field=waitFor(StudyObserver::editor,5000);
            require(field!=null,stage);report.put("editor_open",true);
            report.put("open_to_editor_observed_ns",SystemClock.elapsedRealtimeNanos()-opened);
            stage="set_text";
            Bundle argument=new Bundle();
            argument.putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE,SAMPLE);
            require(field.refresh()&&owner(field)&&editor(field)&&field.isEditable()&&
                field.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT,argument),stage);
            require(waitFor(n->editor(n)&&SAMPLE.equals(text(n.getText())),5000)!=null,stage);
            report.put("text_verified",true);
            stage="press_stop";
            require(click(waitFor(StudyObserver::stop,3000)),stage);
            long stopped=SystemClock.elapsedRealtimeNanos();
            report.put("stop_clicked",true);
            stage="observe_stop";
            require(waitFor(StudyObserver::idle,5000)!=null&&find(StudyObserver::editor)==null&&
                waitFor(StudyObserver::stop,3000)!=null,stage);
            report.put("editor_closed",true).put("idle_restored",true)
                .put("stop_to_idle_observed_ns",SystemClock.elapsedRealtimeNanos()-stopped);
            report.put("actual_task_submitted",false).put("actual_model_calls",0).put("physical_device",false);
            code=Activity.RESULT_OK;
        }catch(Exception|LinkageError failure){
            try{report.put("failed_stage",stage).put("error_class",failure.getClass().getSimpleName())
                .put("window_count",observedWindows).put("overlay_count",observedOverlays)
                .put("agent_overlay_count",observedAgentOverlays).put("node_count",observedNodes)
                .put("match_count",observedMatches);}catch(Exception ignored){}
        }finally{
            result.putString("json",report.toString());
            finish(code,result);
        }
    }
}
