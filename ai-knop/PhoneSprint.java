package nl.lokaal.aiknop;

import android.app.Dialog;
import android.graphics.Color;
import android.os.*;
import android.view.*;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.accessibility.AccessibilityEvent;
import android.widget.*;
import java.util.concurrent.Future;

/**
 * Fixed offline benchmark inside AI-knop's own foreground dialog. Uses the
 * production scanner, route compiler, receipt guard and Android ACTION_CLICK.
 * No external labels, goals, data, coordinates, screenshots or app switches.
 * Each action requires focus, the pinned dialog and a match to the sole
 * test button. Timing rows are written once, after all checks have succeeded.
 */
final class PhoneSprint {
    static final int COUNT=100,CARDS=24;
    private static final String[] ROUTE={"Menu","Collecties","Bibliotheek","Meer opties","Overzicht",
        "Verkennen","Zoeken","Kaart","Home","Vandaag","Week","Details","Afbeeldingen",
        "Informatie","Raster","Zoekresultaten","Lijst","Meer","Filters","Weergave"};
    private final Main owner;
    private final DeviceCheck host;
    private final Handler ui=new Handler(Looper.getMainLooper());
    private final boolean cards,profile,baseline,dense,buttons;
    private final String section;
    final int count;
    private final ReceiptClock checkTime=new ReceiptClock();
    private final long[][] rows;
    private final Phone.Entry[] apps;
    private final Live.Run run;
    private final ReflexPath path;
    private final Controls c=Controls.instance;
    private Dialog panel;
    private TextView button;
    private View target;
    private TextView title;
    private Future<?> pending;
    private int page,at,armed=-1,window=-1,retries,restarts;
    private long begin,accepted,ends,requestSent;
    private boolean closed;
    PhoneSprint(Main owner,DeviceCheck check,int mode){
        this.owner=owner;host=check;
        // A/B modes compare identical routes and guards. Only the timer
        // changes. The original two request formats keep their nine fields.
        buttons=mode==24;profile=mode>=4;baseline=mode>=7&&!buttons;dense=mode==6||mode==9;
        section=host.comparing()?(mode-3)+"/3 · ":"";
        cards=buttons||mode==3||mode==5||mode==8||dense;
        count=buttons?50:cards?CARDS:COUNT;rows=new long[count][profile?13:9];
        String pkg=owner.getPackageName();
        apps=new Phone.Entry[]{new Phone.Entry("Proef","Proef",pkg,".Main")};
        StringBuilder goal=new StringBuilder("Jarvis, druk eerst op ").append(expected(0));
        if(!cards)for(int i=1;i<COUNT;i++)goal.append(", kies ").append(expected(i));
        goal.append(", stop zodra je de knop Help ziet.");
        run=new Live.Run(cards?"Bekijk het resultaat van de proef.":Live.addressed(goal.toString()),false,cards,SystemClock.elapsedRealtime(),true);
        path=cards?null:ReflexPath.compile(run.goal,apps[0]);
    }
    private String expected(int page){return cards?"Boslandschap "+(page+1):page>=COUNT?"Help":ROUTE[page%ROUTE.length];}
    private String progress(){return section+(buttons?"Resultaatknoppen":dense?"Lange lijst":cards?"Resultaatkaarten":"Snelheidsproef")+"   ·   "+page+" / "+count;}
    private int locate(LiveScreen s,int i){
        if(!cards)return s.navigation(expected(i));
        int index=0;
        for(int j=0;j<s.hits.size();j++){
            LiveScreen.Hit h=s.hits.get(j);
            if(!expected(i).equals(h.option.label))continue;
            if(index!=0||!"review".equals(h.option.type))return -1;
            index=j+1;
        }
        return index;
    }
    private int choose(LiveScreen s,int i){
        if(!cards)return path.next(s);
        int index=locate(s,i);
        if(index<1||!s.plainPage())return -1;
        LiveScreen.Hit h=s.hits.get(index-1);
        if(buttons)return c.direct()&&s.duplicates(h)==1&&s.resultButton(h)?index:-1;
        // Same gate as normal browsing. This fixture requires a grouped card
        // and must fail if it would need a per-step confirmation.
        return h.kind==PhoneUI.PAGE&&s.canBrowse(h,true)&&!s.canBrowse(h,false)?index:-1;
    }
    private boolean still(LiveScreen s,LiveScreen.Hit h){
        if(!buttons)return s.stillContent(h,true);
        return c.direct()&&s.duplicates(h)==1&&s.resultButton(h)&&
            PhoneUI.resultButton(h.control,h.origin,h.option.label);
    }
    private boolean retryBeforeTap(int i){
        if(armed>=0||i!=page||i!=at||!focus()||!expected(i).contentEquals(button.getText())||restarts>=3)return false;
        int ms=new int[]{24,55,110}[restarts++];
        ui.postDelayed(()->scan(0,null,null),ms);return true;
    }
    private boolean focus(){
        return !closed&&host.sprinting()&&panel!=null&&panel.isShowing()&&!owner.isFinishing()&&
            !owner.isDestroyed()&&panel.getWindow().getDecorView().hasWindowFocus()&&
            c==Controls.instance&&c.stopReady()&&(!buttons||c.mode==Controls.IDLE&&c.direct())&&SystemClock.elapsedRealtime()<ends;
    }
    void event(AccessibilityEvent e){if(!closed)checkTime.event(e);}
    int seen(){return page;}
    void close(){
        closed=true;run.stop();checkTime.cancel();ui.removeCallbacksAndMessages(null);
        if(pending!=null)pending.cancel(true);
        if(profile&&c!=null)c.live.sampleEvents(false);
        if(panel!=null){try{panel.dismiss();}catch(RuntimeException ignored){}panel=null;}
    }
    void open(){
        if(!cards&&(path==null||path.steps.size()!=COUNT)){host.close("route");return;}
        panel=new Dialog(owner);
        panel.requestWindowFeature(Window.FEATURE_NO_TITLE);
        panel.setOnCancelListener(x->host.close("stop"));panel.setCanceledOnTouchOutside(false);
        LinearLayout body=new LinearLayout(owner);
        body.setOrientation(LinearLayout.VERTICAL);body.setBackgroundColor(Main.NAVY);
        int pad=Math.round(16*owner.getResources().getDisplayMetrics().density);
        body.setPadding(pad,pad,pad,pad);
        title=new TextView(owner);title.setTextColor(Main.MINT);title.setTextSize(20);
        title.setText(progress());body.addView(title);
        TextView desc=new TextView(owner);desc.setTextColor(Color.WHITE);desc.setTextSize(16);
        desc.setText(buttons?"Ik test 50 tikken in dit venster. Met STOP breek je de reeks af.":cards?"Ik test of de foto en de titel één resultaat vormen. Alles blijft op dit toestel.":
            "Ik meet alleen de proefknop in dit venster. Alles blijft op dit toestel.");
        desc.setPadding(0,pad,0,pad);body.addView(desc);
        if(cards){
            ScrollView list=new ScrollView(owner);
            list.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);
            LinearLayout container=new LinearLayout(owner);
            container.setOrientation(LinearLayout.VERTICAL);
            container.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);
            if(buttons){list.setClickable(false);container.setClickable(false);}
            for(int j=0;j<(dense?32:4);j++){
                if(buttons){
                    Button item=new Button(owner);item.setAllCaps(false);
                    item.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);
                    item.setOnTouchListener((v,e)->{
                        if(e.getActionMasked()==MotionEvent.ACTION_DOWN&&!closed)host.close("stop");
                        return true;
                    });
                    container.addView(item,-1,4*pad);
                    if(j==0){target=button=item;}
                    else{
                        item.setText("Strandgezicht "+j);
                        item.setOnClickListener(v->host.close("wrong_card"));
                    }
                    continue;
                }
                LinearLayout card=new LinearLayout(owner);
                card.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);
                card.setGravity(Gravity.CENTER_VERTICAL);card.setBackgroundColor(j%2==0?0xff172c3c:0xff162033);
                ImageView icon=new ImageView(owner);
                icon.setImageResource(android.R.drawable.ic_menu_gallery);
                icon.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);
                card.addView(icon,3*pad,3*pad);
                TextView text=new TextView(owner);text.setTextColor(Color.WHITE);text.setTextSize(16);
                text.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);
                text.setPadding(pad,0,0,0);
                card.addView(text,-1,-2);container.addView(card,-1,4*pad);
                if(j==0){target=card;button=text;}
                else{
                    text.setText("Strandgezicht "+j);
                    card.setOnClickListener(v->host.close("wrong_card"));
                }
            }
            list.addView(container,-1,-2);body.addView(list,-1,8*pad);
        }else{
            target=button=new Button(owner);button.setAllCaps(false);body.addView(button);
        }
        button.setText(expected(0));
        target.setOnClickListener(v->{
            if(!focus()||armed!=page||!expected(page).contentEquals(button.getText())){host.close("stop");return;}
            armed=-1;page++;
            title.setText(progress());
            button.setText(expected(page));
            if(profile)rows[page-1][11]=System.nanoTime()-requestSent;
        });
        Button stop=new Button(owner);stop.setText("STOP");stop.setTextColor(Color.WHITE);stop.setBackgroundColor(0xff982648);
        stop.setOnClickListener(v->host.close("stop"));body.addView(stop);
        panel.setContentView(body);panel.show();
        if(profile&&c!=null)c.live.sampleEvents(true);
        panel.getWindow().setLayout(-1,-2);
        ends=SystemClock.elapsedRealtime()+35000;
        ui.postDelayed(()->{if(!closed)host.close("timeout");},35000);
        ui.postDelayed(()->scan(0,null,null),210);
    }
    // stage 0 = observe, 1 = pre-dispatch validation, 2 = verify result.
    private void scan(int stage,LiveScreen previous,LiveScreen.Hit selected){
        if(closed)return;
        try{
            long enter=System.nanoTime();
            if(!focus()){host.close("hidden");return;}
            int i=at;
            long now=System.nanoTime();
            if(profile&&stage==2&&retries==0){
                rows[i-1][9]=enter-accepted;
                rows[i-1][10]=now-enter;
            }
            if(stage==0&&restarts==0)begin=now;
            pending=LiveScreen.inspect(c,apps,0,run,false,"",false,cards,retries+restarts,(s,error)->{
                if(closed)return;
                pending=null;
                try{
                    if(s==null&&LiveScreen.issue(error)>0&&focus()){
                        if(stage<2&&retryBeforeTap(i))return;
                        if(stage==2&&++retries<=8){ui.postDelayed(()->scan(2,previous,null),54);return;}
                    }
                    if(!focus()||s==null||error!=null||!apps[0].pkg.equals(s.pkg)){
                        host.close("unavailable");return;
                    }
                    if(window==-1)window=s.window;
                    if(s.window!=window||s.window!=c.targetId||!s.bounds.equals(c.targetBounds)){host.close("window");return;}
                    if(stage==2){
                        int idx=locate(s,i);
                        if(page!=i||idx<=0||!s.fresh(s.hits.get(idx-1))||
                           !own(s.hits.get(idx-1))||cards&&!still(s,s.hits.get(idx-1))||previous.key().equals(s.key())){
                            if(++retries<=8){ui.postDelayed(()->scan(2,previous,null),retries<3?18:54);return;}
                            host.close("no_effect");return;
                        }
                        long t=System.nanoTime();
                        long[] row=rows[i-1];
                        row[5]=t-accepted;row[6]=t-begin;row[7]=retries+restarts;row[8]=t-now;
                        retries=restarts=0;
                        if(i==count){
                            if((!cards&&path.next(s)!=ReflexPath.COMPLETE)||run.count()!=count||armed!=-1||page!=count){host.close("proof");return;}
                            host.scores(rows);return;
                        }
                        // Start a new independent observation for the next action.
                        ui.post(()->scan(0,null,null));return;
                    }
                    if(i>=count||page!=i||!expected(i).contentEquals(button.getText())){host.close("unexpected");return;}
                    long[] row=rows[i];
                    if(stage==0){
                        long t=System.nanoTime();row[0]=t-begin;
                        int index=locate(s,i);long found=System.nanoTime();row[1]=found-t;
                        int choice=choose(s,i);row[2]=System.nanoTime()-found;
                        if(choice!=index||choice<=0||!own(s.hits.get(choice-1))){
                            if(!retryBeforeTap(i))host.close(index<=0?"target":choice<=0?"classification":"choice");return;
                        }
                        LiveScreen.Hit hit=s.hits.get(index-1);
                        ui.postDelayed(()->scan(1,s,hit),cards?28:18);return;
                    }
                    int idx=choose(s,i);
                    if(idx<=0||!s.key().equals(previous.key())||!s.masks.equals(previous.masks)){
                        // The entrance animation may invalidate a preflight.
                        // Nothing was dispatched yet. Restart that scan only.
                        if(!retryBeforeTap(i))host.close("stale");return;
                    }
                    LiveScreen.Hit hit=s.hits.get(idx-1);
                    if(!hit.same(selected)||!s.fresh(hit)||!own(hit)||s.duplicates(hit)!=1||cards&&!still(s,hit)){
                        if(!retryBeforeTap(i))host.close("guard");return;
                    }
                    if(!c.clearTarget(hit.box,false)||!focus()||c.window(false,s.pkg,true)==null||
                       !new Live.Decision("choose",idx,0,0,"","Controle",true).allowed(run.goal,s.options,false,cards)||
                       !run.reserve(run.tag(),SystemClock.elapsedRealtime(),s.key(),hit.option)){
                        host.close("guard");return;
                    }
                    armed=i;
                    long dispatched=SystemClock.uptimeMillis();
                    long start=System.nanoTime();requestSent=start;row[3]=start-now;
                    boolean ok=hit.control.performAction(AccessibilityNodeInfo.ACTION_CLICK);
                    accepted=System.nanoTime();row[4]=accepted-start;
                    if(closed)return;
                    if(!ok){host.close("declined");return;}
                    if(!cards)path.committed(s);
                    at++;
                    // Use the same first receipt deadline as an explicit path.
                    // An early read that still sees the old button must wait.
                    // Paired ABBA blocks, same content, layout and guards.
                    boolean classic=baseline||host.comparing()&&(i%4==0||i%4==3);
                    if(classic)ui.postDelayed(()->scan(2,s,null),ReflexPath.CHECK_AFTER);
                    else checkTime.arm(window,s.pkg,dispatched,(early,scrolled)->{
                        if(profile&&early)row[12]=1;
                        scan(2,s,null);
                    });
                }catch(RuntimeException e){host.close("read_error");}
            });
        }catch(RuntimeException e){host.close("unavailable");}
    }
    private boolean own(LiveScreen.Hit h){
        int[] p=new int[2];button.getLocationOnScreen(p);
        return (cards?"review":"nav").equals(h.option.type)&&h.control!=null&&h.origin!=null&&
            h.box!=null&&button.isShown()&&target.isShown()&&target.isEnabled()&&
            button.isEnabled()&&button.getWidth()>0&&button.getHeight()>0&&
            h.box.contains(p[0]+button.getWidth()/2,p[1]+button.getHeight()/2)&&
            h.option.label.contentEquals(button.getText())&&h.control.getWindowId()==window&&
            apps[0].pkg.contentEquals(h.control.getPackageName())&&
            (cards&&!buttons?"android.widget.LinearLayout":"android.widget.Button").equals(h.control.getClassName())&&
            (buttons?h.control.equals(h.origin):!cards||!h.control.equals(h.origin)&&h.origin.getWindowId()==window&&
             "android.widget.TextView".equals(h.origin.getClassName())&&apps[0].pkg.contentEquals(h.origin.getPackageName()));
    }
}
