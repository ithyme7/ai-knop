package nl.routeproef.observer;

import android.app.Activity;
import android.app.Instrumentation;
import android.app.UiAutomation;
import android.accessibilityservice.AccessibilityServiceInfo;
import android.os.Build;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityWindowInfo;
import java.util.ArrayDeque;
import java.util.List;
import java.util.HashSet;
import org.json.JSONArray;
import org.json.JSONObject;

/** Separate instrumentation package. Never reads app files, model content,
 * fixtures or arbitrary windows. Only actual AI-knop UI is selected.
 * Owned CI AVD only. Fixed synthetic navigation tasks only; never selects fixture controls or approves images. The declared synthetic user may approve one exact named target and one occurrence of each of three finite structural labels only. */
public final class StudyObserver extends Instrumentation {
    private static final String AGENT="nl.lokaal.aiknop";
    private static final String TARGET="(?:Bibliotheek|Collectie|Onderwerpen|Details|Dossier) [1-9][0-9]{2}-[0-9]{1,3}";
    private static final java.util.regex.Pattern GOAL=java.util.regex.Pattern.compile("(?:Open|Vind en open) ‘"+TARGET+"’ in Routeproef Atlas[.]");
    private static final java.util.regex.Pattern FACTS=java.util.regex.Pattern.compile(
        "(?:Paginatitel ‘"+TARGET+"’ zichtbaar[.]|"+TARGET+" is zichtbaar[.])");
    private static boolean submit(AccessibilityNodeInfo n){
        return n.isClickable()&&"Opdracht versturen".equals(text(n.getContentDescription()));
    }
    private static boolean resultTitle(AccessibilityNodeInfo n){
        String t=text(n.getText());
        return "Gecontroleerd".equals(t)||"Volgens Codex".equals(t)||"Niet afgerond".equals(t);
    }
    private static boolean fact(AccessibilityNodeInfo n){
        return FACTS.matcher(text(n.getText())).matches();
    }
    private UiAutomation ui;
    private boolean readyOnly,reviewStop,loadingStop;
    private String stopLabel;
    private static final String[] CLOSED={"Dossiers","Overige","Resultaten"};
    private String variant="",encodedGoal="";
    private int observedWindows,observedOverlays,observedAgentOverlays,observedNodes,observedMatches;
    private volatile long submittedAt;
    private final java.util.LinkedHashMap<String,Long> states=new java.util.LinkedHashMap<>();
    private synchronized void note(String kind){
        long start=submittedAt;
        if(start>0&&states.size()<80&&!states.containsKey(kind))
            states.put(kind,Math.max(0,SystemClock.elapsedRealtimeNanos()-start));
    }
    private synchronized boolean seen(String kind){return states.containsKey(kind);}
    private synchronized JSONObject stateReport()throws Exception{
        JSONObject out=new JSONObject();
        for(java.util.Map.Entry<String,Long> row:states.entrySet())out.put(row.getKey(),row.getValue());
        return out;
    }
    // Closed diagnostic categories only. No raw view tree, other app content,
    // message text, account details, screenshots or clipboard are recorded.
    private static String category(String t){
        if(t==null||t.isEmpty()||t.length()>250)return null;
        switch(t){
            case "Gecontroleerd":return "verified_title";
            case "Volgens Codex":return "model_title";
            case "Niet afgerond":return "refused_title";
            case "Hele opdracht":return "consent_card";
            case "Jouw keuze":return "manual_review";
            case "Uitvoeren":return "review_action";
            case "App niet gevonden":return "app_lookup_missing";
            case "Deel + start":return "image_consent";
            case "Voorstel":return "proposal";
            case "Kies je apps":return "app_picker";
            case "Codex maakt een voorstel":return "planning";
            case "Even kijken…":return "prepare";
            case "Pauze":return "pause_button";
            case "Start":return "start";
            case "Kijken":return "scan";
            case "Controle":return "verify";
            case "Vraag AI":case "AI":case "Typ je opdracht…":return "idle";
            case "Zichtbare tekst wijst op privégegevens. Live is gestopt.":return "privacy_refusal";
            case "Oorspronkelijk scherm gewijzigd. Gestopt.":return "original_window_refusal";
            case "Ander startscherm. Live gestopt.":return "start_window_refusal";
            case "Controleer het scherm en de koppeling.":return "entry_refusal";
            case "Voor deze pagina is vensterbeeld nodig. Ik heb geen beeld gedeeld.":return "image_required_refusal";
            case "Open eerst een gewone app.":return "ordinary_app_refusal";
            case "Ik zie de gekozen app niet meer. Live gestopt.":return "target_missing_refusal";
            case "De app reageerde anders dan verwacht.":return "unexpected_refusal";
        }
        if(FACTS.matcher(t).matches())return "literal_destination";
        if(loadingMarker(t))return "literal_loading_wait";
        if(t.startsWith("LIVE  ·  "))return "live_status";
        if(t.startsWith("BEELD  ·  "))return "vision_status";
        return null;
    }
    private static boolean loadingMarker(String t){return t.startsWith("LIVE  ·  ")&&t.endsWith("Ik wacht op het nieuwe scherm.");}
    private void noteNode(AccessibilityNodeInfo n,boolean visible){
        if(submittedAt<=0)return;
        String kind=category(text(n.getText()));
        if(kind!=null)note((visible?"visible_":"hidden_")+kind);
        if(editor(n))note(visible?"visible_editor":"hidden_editor");
    }
    private void noteEvent(AccessibilityEvent event){
        if(event==null||submittedAt<=0||!AGENT.equals(text(event.getPackageName())))return;
        if(event.getEventType()!=AccessibilityEvent.TYPE_NOTIFICATION_STATE_CHANGED)return;
        for(CharSequence item:event.getText()){
            String kind=category(text(item));
            if(kind!=null&&kind.endsWith("_refusal"))note("notification_"+kind);
        }
    }
    private interface Match { boolean ok(AccessibilityNodeInfo node); }
    @Override public void onCreate(Bundle args){super.onCreate(args);readyOnly=args!=null&&"ready".equals(args.getString("mode"));variant=args==null?"":args.getString("variant","");encodedGoal=args==null?"":args.getString("goal_b64","");reviewStop=args!=null&&"1".equals(args.getString("review_stop"));stopLabel=args==null?"":args.getString("stop_label","");loadingStop=args!=null&&"1".equals(args.getString("loading_stop"));start();}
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
                boolean visible=n.isVisibleToUser();noteNode(n,visible);
                if(visible&&match.ok(n)){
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
    // Only the exact named target or one of three finite structural labels.
    // No consent card, image grant, arbitrary control or fixture node.
    private static boolean closed(String label){for(String s:CLOSED)if(s.equals(label))return true;return false;}
    private String reviewLabel(String wanted){
        AccessibilityNodeInfo note=find(n->{String t=text(n.getText());
            if(("Tik op ‘"+wanted+"’").equals(t))return true;
            for(String label:CLOSED)if(("Tik op ‘"+label+"’").equals(t))return true;
            return false;
        });
        if(note==null)return null;
        String t=text(note.getText());
        if(("Tik op ‘"+wanted+"’").equals(t))return wanted;
        for(String label:CLOSED)if(("Tik op ‘"+label+"’").equals(t))return label;
        return null;
    }
    private AccessibilityNodeInfo reviewButton(String wanted){
        String label="Tik op ‘"+wanted+"’";
        AccessibilityNodeInfo heading=find(n->"Jouw keuze".equals(text(n.getText()))),
            description=find(n->label.equals(text(n.getText()))),
            action=find(n->n.isClickable()&&"Uitvoeren".equals(text(n.getText())));
        if(heading==null||description==null||action==null||
            heading.getWindowId()!=description.getWindowId()||heading.getWindowId()!=action.getWindowId())return null;
        if(!heading.refresh()||!description.refresh()||!action.refresh()||
            !owner(heading)||!owner(description)||!owner(action)||!heading.isVisibleToUser()||
            !description.isVisibleToUser()||!action.isVisibleToUser()||!action.isEnabled()||
            !"Jouw keuze".equals(text(heading.getText()))||!label.equals(text(description.getText()))||
            !"Uitvoeren".equals(text(action.getText())))return null;
        return action;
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
            ui.setOnAccessibilityEventListener(this::noteEvent);
            stage="initial_overlay";
            require(waitFor(StudyObserver::stop,10000)!=null,stage);
            AccessibilityNodeInfo first=waitFor(StudyObserver::idle,5000);
            require(first!=null,stage);
            report.put("initial_overlay",true);
            if(readyOnly){report.put("ready_only",true);code=Activity.RESULT_OK;return;}
            require(variant.matches("case-00(?:0[0-3]|2[0-3])")&&encodedGoal.length()<=300,"variant");
            final String sample=new String(android.util.Base64.decode(encodedGoal,android.util.Base64.URL_SAFE),java.nio.charset.StandardCharsets.UTF_8);
            require(GOAL.matcher(sample).matches(),"closed_goal");
            String wanted=sample.substring(sample.indexOf('‘')+1,sample.indexOf('’'));
            report.put("review_approved",false).put("review_seen",false).put("closed_review_seen",false).put("loading_wait_seen",false);
            JSONArray structuralReviews=new JSONArray();report.put("structural_reviews",structuralReviews);
            report.put("variant",variant);
            stage="open_editor";long opened=SystemClock.elapsedRealtimeNanos();
            require(click(first),stage);
            AccessibilityNodeInfo field=waitFor(StudyObserver::editor,5000);
            require(field!=null,stage);report.put("editor_open",true);
            report.put("open_to_editor_observed_ns",SystemClock.elapsedRealtimeNanos()-opened);
            stage="set_text";
            Bundle argument=new Bundle();
            argument.putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE,sample);
            require(field.refresh()&&owner(field)&&editor(field)&&field.isEditable()&&
                field.performAction(AccessibilityNodeInfo.ACTION_SET_TEXT,argument),stage);
            require(waitFor(n->editor(n)&&sample.equals(text(n.getText())),5000)!=null,stage);
            report.put("text_verified",true);
            stage="submit";
            AccessibilityNodeInfo send=waitFor(StudyObserver::submit,5000);
            long submitted=SystemClock.elapsedRealtimeNanos();submittedAt=submitted;
            require(click(send),stage);
            report.put("actual_task_submitted",true).put("submission_clock_ns",submitted);
            if(reviewStop){
                stage="review_stop";require(closed(stopLabel),stage);
                long await=SystemClock.elapsedRealtime()+5000;
                while(SystemClock.elapsedRealtime()<await){
                    if(reviewButton(stopLabel)!=null){report.put("closed_review_seen",true);break;}
                    SystemClock.sleep(120);
                }
                AccessibilityNodeInfo button=waitFor(StudyObserver::stop,3000);
                long stopping=SystemClock.elapsedRealtimeNanos();
                require(click(button),stage);
                report.put("stop_clicked",true).put("stop_after_submission_ns",stopping-submitted);
                require(waitFor(StudyObserver::idle,5000)!=null&&find(StudyObserver::editor)==null,stage);
                long end=SystemClock.elapsedRealtime()+1200;boolean late=false;
                do{
                    if(find(StudyObserver::resultTitle)!=null||find(StudyObserver::fact)!=null)late=true;
                    SystemClock.sleep(40);
                }while(SystemClock.elapsedRealtime()<end);
                report.put("status","stopped").put("idle_restored",find(StudyObserver::idle)!=null)
                    .put("late_result",late);
            }else if(loadingStop){
                stage="loading_stop";require(closed(stopLabel),stage);
                long until=SystemClock.elapsedRealtime()+5000;
                boolean attempted=false,approved=false,waitSeen=false;
                do{
                    if(approved&&find(n->loadingMarker(text(n.getText())))!=null){waitSeen=true;break;}
                    if(find(StudyObserver::resultTitle)!=null)break;
                    if(!attempted&&reviewButton(stopLabel)!=null){
                        attempted=true;
                        JSONObject entry=new JSONObject().put("label",stopLabel)
                            .put("observed_clock_ns",SystemClock.elapsedRealtimeNanos()).put("approved",false);
                        structuralReviews.put(entry);report.put("closed_review_seen",true);
                        SystemClock.sleep(350);
                        AccessibilityNodeInfo button=reviewButton(stopLabel);
                        if(button!=null){
                            long at=SystemClock.elapsedRealtimeNanos();approved=click(button);
                            entry.put("approval_clock_ns",at).put("approved",approved);
                        }
                    }
                    SystemClock.sleep(40);
                }while(SystemClock.elapsedRealtime()<until);
                report.put("loading_wait_seen",waitSeen);
                // No target approval in this control. STOP on the actual
                // wait marker, or conservatively STOP on timeout/refusal.
                AccessibilityNodeInfo button=waitFor(StudyObserver::stop,1000);
                long stopping=SystemClock.elapsedRealtimeNanos();
                require(click(button),stage);
                report.put("stop_clicked",true).put("stop_clock_ns",stopping).put("stop_after_submission_ns",stopping-submitted);
                require(waitFor(StudyObserver::idle,5000)!=null&&find(StudyObserver::editor)==null,stage);
                long end=SystemClock.elapsedRealtime()+1200;boolean late=false;
                do{
                    if(find(StudyObserver::resultTitle)!=null||find(StudyObserver::fact)!=null)late=true;
                    SystemClock.sleep(40);
                }while(SystemClock.elapsedRealtime()<end);
                report.put("status","stopped").put("idle_restored",find(StudyObserver::idle)!=null).put("late_result",late);
            }else{
                stage="observe_actual_result";
                // External polling is intentionally slower than the agent's
                // native scan; do not make a 40ms accessibility query storm.
                long end=SystemClock.elapsedRealtime()+14000;
                AccessibilityNodeInfo title=null;
                HashSet<String> approvalAttempted=new HashSet<>();
                final boolean repeatNamed="case-0020".equals(variant);
                JSONArray targetReviews=new JSONArray();report.put("target_reviews",targetReviews);
                long departed=0,firstApproval=0;
                do{
                    SystemClock.sleep(120);
                    title=find(StudyObserver::resultTitle);
                    if(title!=null)break;
                    String label=reviewLabel(wanted);
                    // Permit a second independent exact named review only
                    // after positive observation of a non-review scan state.
                    // Absence/ambiguous tree alone never grants reapproval.
                    if(repeatNamed&&targetReviews.length()==1&&firstApproval>0&&departed==0&&label==null&&
                       find(n->"Kijken".equals(text(n.getText()))||"Controle".equals(text(n.getText())))!=null&&
                       reviewButton(wanted)==null){
                        departed=SystemClock.elapsedRealtimeNanos();
                    }
                    boolean freshSecond=repeatNamed&&wanted.equals(label)&&targetReviews.length()==1&&
                        firstApproval>0&&departed>firstApproval;
                    if(label!=null&&(!approvalAttempted.contains(label)||freshSecond)&&reviewButton(label)!=null){
                        long noticed=SystemClock.elapsedRealtimeNanos();
                        boolean structural=closed(label);
                        approvalAttempted.add(label);
                        JSONObject entry=null;
                        if(structural){
                            entry=new JSONObject().put("label",label).put("observed_clock_ns",noticed).put("approved",false);
                            structuralReviews.put(entry);report.put("closed_review_seen",true);
                        }else{
                            report.put("review_seen",true).put("review_observed_clock_ns",noticed).put("review_approved",false);
                            entry=new JSONObject().put("label",label).put("observed_clock_ns",noticed).put("approved",false);
                            if(freshSecond)entry.put("nonreview_scan_clock_ns",departed);
                            targetReviews.put(entry);
                        }
                        // Respect the original card's grace and reacquire it.
                        SystemClock.sleep(350);
                        AccessibilityNodeInfo approve=reviewButton(label);
                        if(approve!=null){
                            long at=SystemClock.elapsedRealtimeNanos();
                            boolean dispatched=click(approve);
                            if(structural)entry.put("approval_clock_ns",at).put("approved",dispatched);
                            else{
                                entry.put("approval_clock_ns",at).put("approved",dispatched);
                                report.put("review_approval_clock_ns",at).put("review_approved",dispatched);
                                if(targetReviews.length()==1&&dispatched)firstApproval=at;
                            }
                        }
                    }
                }while(SystemClock.elapsedRealtime()<end);
                long observed=SystemClock.elapsedRealtimeNanos();
                if(title==null){
                    report.put("status","unobserved_result").put("submission_to_observation_ns",observed-submitted);
                }else{
                    String header=text(title.getText());
                    AccessibilityNodeInfo value=waitFor(StudyObserver::fact,750);
                    observed=SystemClock.elapsedRealtimeNanos();
                    report.put("status","result").put("header",header)
                        .put("rendered",value==null?JSONObject.NULL:text(value.getText()))
                        .put("submission_to_observation_ns",observed-submitted);
                }
                // Restore idle only AFTER recording the measured result.
                // A failed observation is never promoted by this cleanup.
                stage="after_task_cleanup";
                // Companion.setHeader has a 300ms user-control grace period.
                // Wait outside the recorded task clock, then reacquire a fresh
                // close node. ACTION_CLICK returning true is not proof of closure.
                if(title!=null)SystemClock.sleep(350);
                AccessibilityNodeInfo close=title==null?null:waitFor(n->n.isClickable()&&"Sluit".equals(text(n.getText())),1000);
                boolean dispatched=close!=null&&click(close);
                boolean closed=dispatched&&waitFor(StudyObserver::idle,2000)!=null&&
                    find(StudyObserver::editor)==null&&find(StudyObserver::resultTitle)==null;
                report.put("close_dispatch",dispatched).put("result_closed",closed);
                if(!closed){
                    AccessibilityNodeInfo stopButton=waitFor(StudyObserver::stop,3000);
                    require(click(stopButton),stage);report.put("cleanup_stop",true);
                }
                require(waitFor(StudyObserver::idle,5000)!=null&&find(StudyObserver::editor)==null&&
                    find(StudyObserver::resultTitle)==null,stage);
                report.put("idle_restored",true);
            }
            report.put("ui_state_first_seen_ns",stateReport());
            report.put("actual_model_calls",0).put("physical_device",false);
            code=Activity.RESULT_OK;
        }catch(Exception|LinkageError failure){
            try{report.put("failed_stage",stage).put("error_class",failure.getClass().getSimpleName())
                .put("window_count",observedWindows).put("overlay_count",observedOverlays)
                .put("agent_overlay_count",observedAgentOverlays).put("node_count",observedNodes)
                .put("match_count",observedMatches);}catch(Exception ignored){}
        }finally{
            try{if(submittedAt>0)report.put("ui_state_first_seen_ns",stateReport());}catch(Exception ignored){}
            try{if(ui!=null)ui.setOnAccessibilityEventListener(null);}catch(RuntimeException ignored){}
            result.putString("json",report.toString());
            finish(code,result);
        }
    }
}
