package nl.lokaal.aiknop;

import android.app.Dialog;
import android.graphics.Rect;
import android.os.*;
import android.view.*;
import android.view.accessibility.AccessibilityNodeInfo;
import android.widget.*;
import java.util.concurrent.Future;
import org.json.JSONObject;

/**
 * Three synthetic menus for the existing authenticated Termux device check.
 * No pixels, external apps, custom text, model-defined targets or coordinates.
 * The grader refuses an unexpected selection. It never picks a replacement.
 */
final class MenuTrial {
    private static final String GOAL="Lees bij de boekenverzamelingen in Atlas welke rubriek zichtbaar is, ‘Thema’ of ‘Taal’. Geef de naam in één woord.";
    private final Main owner;
    private final DeviceCheck host;
    private final Controls c=Controls.instance;
    private final Handler ui=new Handler(Looper.getMainLooper());
    private final String[] route={"Menu","Bibliotheek","Collecties"};
    private final Phone.Entry[] apps;
    private final long start=now();
    private final Live.Run run=new Live.Run(GOAL,false,false,start,true);
    private final RunTiming timing=new RunTiming(start);
    private final String answer=new java.util.Random().nextBoolean()?"Taal":"Thema";
    private final boolean original,simulateTyping,hold;
    private Dialog panel;
    private LinearLayout board;
    private Button target;
    private Future<?> pending;
    private int step,model,local,verified,scans,window=-1;
    private boolean closed,shared,armed,passed;
    private String last="";
    private static long now(){return SystemClock.elapsedRealtime();}
    MenuTrial(Main owner,DeviceCheck host,int mode){
        this.owner=owner;this.host=host;
        if(mode==19)route[1]="Overzicht";
        original=mode==20;simulateTyping=mode==21||mode==22;hold=mode==21;
        apps=new Phone.Entry[]{new Phone.Entry("Atlas","Atlas",owner.getPackageName(),".Main")};
    }
    private int dp(int px){return Math.round(px*owner.getResources().getDisplayMetrics().density);}
    private boolean ready(){
        return !closed&&host.sprinting()&&Controls.instance==c&&c.direct()&&c.stopReady()&&
            (!simulateTyping||c.mode==Controls.IDLE)&&
            !owner.isDestroyed()&&!owner.isFinishing()&&panel.isShowing()&&
            panel.getWindow().getDecorView().hasWindowFocus()&&now()-start<60000;
    }
    void open(){
        if(!ModelLink.trialReady()||!c.direct()||run.reading||simulateTyping&&c.mode!=Controls.IDLE){host.close("busy");return;}
        panel=new Dialog(owner);
        panel.requestWindowFeature(Window.FEATURE_NO_TITLE);
        panel.setCanceledOnTouchOutside(false);
        panel.setOnCancelListener(v->host.close("stop"));
        board=new LinearLayout(owner);
        board.setBackgroundColor(Main.NAVY);
        board.setOrientation(LinearLayout.VERTICAL);
        int pad=dp(18);
        board.setPadding(pad,pad,pad,pad);
        draw();
        panel.setContentView(board);panel.show();
        panel.getWindow().setTitle("AI-knop · Menuproef");
        panel.getWindow().setLayout(-1,-2);
        timing.enter(RunTiming.APP,now());
        if(simulateTyping){
            // Simulate the editor presence byte, never read or write text.
            // Both arms have the same 2.2 s lead and 160 ms arm interval.
            ModelLink.textHint(this,true);
            ui.postDelayed(()->{
                if(!ready()||c.mode!=Controls.IDLE){host.close("stop");return;}
                if(hold)ModelLink.typingToTask(this);
                else ModelLink.textHint(this,false);
                ui.postDelayed(()->{
                    if(!ready()||c.mode!=Controls.IDLE){host.close("stop");return;}
                    ModelLink.phase(5);
                    ui.postDelayed(this::observe,405);
                },160);
            },2200);
        }else ui.postDelayed(this::observe,405);
        ui.postDelayed(()->{if(!closed)host.close("timeout");},60000);
    }
    private Button button(String text){
        Button b=new Button(owner);b.setText(text);b.setAllCaps(false);
        // Like PhoneSprint, these are ordinary generated menu items. A
        // physical touch cancels the exercise and cannot supply its receipt.
        b.setOnTouchListener((view,event)->{
            if(event.getActionMasked()==MotionEvent.ACTION_DOWN&&!closed)host.close("stop");
            return true;
        });
        b.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);
        b.setTextColor(Main.LIGHT);
        b.setBackgroundColor(0xff183245);b.setOnClickListener(this::pressed);
        return b;
    }
    private void draw(){
        board.removeAllViews();
        TextView caption=new TextView(owner);
        caption.setText("AI-knop    /    Menuproef    ·    "+(step+1)+" van 4");
        caption.setTextColor(Main.MINT);caption.setTextSize(17);
        // Decorative duplicate of the dialog title. Keep all controls exposed.
        caption.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
        board.addView(caption,-1,dp(45));
        // The entire dialog, including the answer, must retain exactly
        // the pinned window bounds through the final independent scan.
        Button help=button("Help");
        View first,second;
        if(step==3){
            TextView t=new TextView(owner);t.setText(answer);t.setTextSize(20);t.setTextColor(Main.MINT);
            t.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);
            first=t;second=help;target=null;
        }else{
            target=button(route[step]);
            first=step%2==0?target:help;
            second=step%2==0?help:target;
        }
        board.addView(first,-1,dp(62));
        board.addView(new View(owner),-1,dp(6));
        board.addView(second,-1,dp(62));
    }
    private void pressed(View which){
        if(closed)return;
        if(!armed||which!=target||!ready()||step>=3){host.close("stop");return;}
        armed=false;
        last="Tik op ‘"+route[step]+"’";
        step++;run.progressed(now());draw();
        timing.enter(RunTiming.APP,now());
        ui.postDelayed(this::observe,135);
    }
    private interface Checked {void accept(LiveScreen s) throws Exception;}
    private void inspect(Checked action){
        if(!ready()){host.close("hidden");return;}
        int at=step;
        timing.enter(RunTiming.SCAN,now());scans++;
        pending=LiveScreen.inspect(c,apps,0,run,false,"",false,true,1,window>=0,(s,error)->{
            if(closed)return;
            pending=null;
            timing.enter(RunTiming.CORE,now());
            try{
                if(!ready()||at!=step||error!=null||s==null){end(1);return;}
                if(window<0)window=s.window;
                if(window!=s.window||window!=c.targetId||!s.bounds.equals(c.targetBounds)||
                   !s.pkg.equals(owner.getPackageName())||!s.masks.isEmpty()){end(2);return;}
                if(s.navigation("Help")<1){end(3);return;}
                if(s.hits.size()!=(step==3?2:3)){end(17);return;}
                if(!"back".equals(s.hits.get(s.hits.size()-1).option.type)){end(18);return;}
                if(step==3){
                    if(s.seenTargets.size()!=1||!s.seenTargets.contains(answer)){end(4);return;}
                }else{
                    if(s.navigation(route[step])<1){end(19);return;}
                    if(!s.lookaheadMenu()){end(5);return;}
                }
                action.accept(s);
            }catch(Exception e){end(6);}
        });
    }
    private void observe(){
        if(closed)return;
        inspect(s->{
            if(!ModelLink.trialReady()||!run.begin(run.tag(),now())){end(7);return;}
            int tick=run.tick;
            JSONObject data=s.payload(run,apps,last).put("instant",true).put("task",true);
            if(!original)data.put("lookaheadWindow",step<3?Integer.valueOf(window):JSONObject.NULL);
            if(!shared){ModelLink.signal(0,0,RunSignals.LAB);shared=true;}
            timing.enter(RunTiming.DECISION,now());
            ModelLink.decide(data,null,run.id,tick,(d,error)->{
                if(closed)return;
                timing.enter(RunTiming.CORE,now());
                if(!ready()||error!=null||d==null||!run.receive(run.tag(),run.id,tick,now())){end(8);return;}
                if(!d.local)model++;
                if(!d.allowed(GOAL,s.options,false,false)){end(9);return;}
                if(step==3){
                    if(d.local||!"done".equals(d.action)||!answer.equalsIgnoreCase(d.text.trim().replaceFirst("[.]$",""))){
                        end(10);return;
                    }
                    inspect(fresh->end(fresh.key().equals(s.key())?0:11));return;
                }
                if(!"choose".equals(d.action)||s.navigation(route[step])!=d.index){end(12);return;}
                inspect(fresh->click(s,fresh,d));
            });
        });
    }
    private void click(LiveScreen before,LiveScreen after,Live.Decision decision){
        if(!before.key().equals(after.key())||after.navigation(route[step])!=decision.index||
           decision.verified&&(original||!before.sameLookaheadMenu(after,decision))){end(13);return;}
        LiveScreen.Hit h=after.hits.get(decision.index-1);
        int[] loc=new int[2];target.getLocationOnScreen(loc);
        Rect area=new Rect(loc[0],loc[1],loc[0]+target.getWidth(),loc[1]+target.getHeight());
        if(h.control==null||!before.hits.get(decision.index-1).same(h)||h.box==null||
           !area.contains(h.box.centerX(),h.box.centerY())||!after.fresh(h)||after.duplicates(h)!=1||
           h.action!=AccessibilityNodeInfo.ACTION_CLICK||h.control.getWindowId()!=window||
           !ready()||!run.reserve(run.tag(),now(),after.key(),h.option)){end(14);return;}
        if(decision.local)local++;
        if(decision.verified)verified++;
        armed=true;int at=step;
        if(!h.control.performAction(AccessibilityNodeInfo.ACTION_CLICK)){armed=false;end(15);return;}
        ui.postDelayed(()->{if(!closed&&armed&&at==step)end(16);},1100);
    }
    private void end(int code){
        if(closed)return;
        passed=code==0;
        long finish=now();
        host.menuResult(code,step,local,verified,model,finish-start,timing.values(finish)[RunTiming.DECISION]);
    }
    void close(){
        closed=true;armed=false;run.stop();ui.removeCallbacksAndMessages(null);
        if(pending!=null)pending.cancel(true);
        if(simulateTyping){ModelLink.textHint(this,false);ModelLink.phase(0);}
        if(shared){
            long finish=now();
            if(passed)ModelLink.signal(finish-start,0,RunSignals.ARRIVED);
            ModelLink.measure(passed?"proef-gelukt":"proef-gestopt",step,finish-start,model,scans,timing.values(finish));
        }
        if(panel!=null)try{panel.dismiss();}catch(RuntimeException ignored){}
    }
}
