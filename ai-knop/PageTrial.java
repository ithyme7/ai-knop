package nl.lokaal.aiknop;

import android.app.Dialog;
import android.graphics.*;
import android.os.*;
import android.view.*;
import android.view.accessibility.*;
import android.widget.*;
import java.util.*;
import java.util.concurrent.Future;
import java.io.ByteArrayOutputStream;
import org.json.JSONObject;

/**
 * An explicitly requested on-device trial with a new table on every run.
 * Only the private, generated ScrollView is rendered to the image buffer.
 * There is no screenshot, URL, input string, executable target or external
 * application. The oracle can reject an answer but cannot pick its steps.
 */
final class PageTrial {
    private static final String QUESTION="Welke zaal in deze lijst is het goedkoopst voor minstens zes personen en wat kost die?";
    private static final String GOAL="Lees de hele tabel en bepaal welke zaal met minstens zes plaatsen het goedkoopst is. Geef alleen de naam van die zaal, de prijs in cijfers en de namen van de eerste en laatste zaal in de tabel. Geef alle vier de antwoorden in die volgorde.";
    private static final String[] POOL={"Akker","Brem","Ceder","Duin","Esdoorn","Fazant","Geul","Hazelaar",
        "Iris","Jasmijn","Klimop","Laurier","Maan","Nachtegaal","Oever","Park","Riet","Spiegel",
        "Tulp","Uil","Vlier","Weide","Zilver","Zon","Bloem","Dageraad","Zwaluw","Valk","Wolk","Libel"};
    private final Main owner;
    private final DeviceCheck host;
    private final Controls c=Controls.instance;
    private final Handler ui=new Handler(Looper.getMainLooper());
    private final ScrollPath motion=new ScrollPath();
    private final PageSeek.Pacer pacer=new PageSeek.Pacer();
    private final Phone.Entry[] apps;
    private final Random rng=new Random();
    private final ArrayList<String> names=new ArrayList<>(Arrays.asList(POOL));
    private final int[] costs=new int[24],capacity=new int[24];
    private final long[][] log=new long[26][10];
    private final Live.Run run;
    private final boolean question,guardProbe;
    private long guardMillis;
    private Dialog panel;
    private ScrollView sheet;
    private HorizontalScrollView filters;
    private boolean mixed(){return filters!=null;}
    private FrameLayout canvas;
    private TextView title;
    private int row,winner,window=-1,revision,events,scans,reads,misses,seen,count,model,step;
    private long started,begin;
    private boolean closed,shared,head,verified;
    private RunTiming timing;
    private String previous="",last="";
    private Future<?> pending;
    private LiveScreen.Hit origin;
    PageTrial(Main o,DeviceCheck h,boolean ordinary,boolean mixed,boolean recovery){
        owner=o;host=h;question=ordinary;guardProbe=recovery;
        if(mixed)filters=new HorizontalScrollView(o);
        run=new Live.Run(question?QUESTION:GOAL,false,true,SystemClock.elapsedRealtime(),true);
        apps=new Phone.Entry[]{new Phone.Entry("Zaalgids","Zaalgids",o.getPackageName(),".Main")};
    }
    private int dp(int px){return Math.round(px*owner.getResources().getDisplayMetrics().density);}
    private static long now(){return SystemClock.elapsedRealtime();}
    private TextView label(String name,int size,int color){
        TextView t=new TextView(owner);t.setText(name);t.setTextSize(size);t.setTextColor(color);
        t.setGravity(Gravity.CENTER_VERTICAL);t.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);
        t.setSingleLine(true);return t;
    }
    private boolean focus(){
        return !closed&&host.sprinting()&&panel!=null&&panel.isShowing()&&!owner.isFinishing()&&
               !owner.isDestroyed()&&panel.getWindow().getDecorView().hasWindowFocus()&&
               c==Controls.instance&&c.stopReady()&&now()-started<74000;
    }
    void open(){
        started=begin=now();
        if(!run.reading||run.readPage==question||!ModelLink.trialReady()){host.close("busy");return;}
        panel=new Dialog(owner);panel.requestWindowFeature(Window.FEATURE_NO_TITLE);
        panel.setOnCancelListener(v->host.close("stop"));panel.setCanceledOnTouchOutside(false);
        LinearLayout body=new LinearLayout(owner);
        body.setOrientation(LinearLayout.VERTICAL);body.setBackgroundColor(Main.NAVY);
        int pad=dp(12);body.setPadding(pad,pad,pad,pad);
        title=label("Leesproef  ·  24 zalen",18,Main.MINT);body.addView(title,-1,dp(38));
        body.addView(label("Codex ziet alleen de gemaakte oefentabel.",14,Main.LIGHT),-1,dp(39));
        if(mixed()){
            // A real horizontal strip next to the vertical table. It must
            // stay at its initial position throughout the run.
            filters.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);
            filters.setHorizontalScrollBarEnabled(false);
            filters.addView(label("Zalen      Faciliteiten      Omgeving      Tarieven      Bereikbaarheid      Voorzieningen      Capaciteit",15,Main.LIGHT),-2,-1);
            body.addView(filters,-1,dp(36));
        }
        row=dp(65);sheet=new ScrollView(owner);sheet.setSmoothScrollingEnabled(true);
        sheet.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);
        sheet.setVerticalScrollBarEnabled(false);sheet.setOverScrollMode(View.OVER_SCROLL_NEVER);
        LinearLayout list=new LinearLayout(owner);list.setOrientation(LinearLayout.VERTICAL);
        list.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);
        Collections.shuffle(names,rng);
        for(int i=0;i<24;i++){costs[i]=43+rng.nextInt(50);capacity[i]=2+rng.nextInt(10);}
        // In the short case, the answer is always before the initial
        // viewport. A cheaper ineligible alternative is initially visible.
        int best=question?rng.nextInt(8):4+rng.nextInt(16),bait=question?8+rng.nextInt(4):(best+7)%24;
        costs[best]=23+rng.nextInt(16);capacity[best]=6+rng.nextInt(4);
        costs[bait]=15;capacity[bait]=3;winner=-1;
        for(int i=0;i<24;i++){
            if(capacity[i]>=6&&(winner<0||costs[i]<costs[winner]))winner=i;
            TextView t=label(names.get(i)+"   ·   "+costs[i]+" euro   ·   "+capacity[i]+" plaatsen",15,Color.WHITE);
            t.setPadding(dp(8),0,0,0);
            t.setBackgroundColor(i%2==0?0xff152237:0xff162b3c);list.addView(t,-1,row);
        }
        sheet.addView(list,-1,-2);
        // Draw through the parent so Android applies its actual content
        // translation and clipping, including the last partial viewport.
        canvas=new FrameLayout(owner);canvas.addView(sheet,-1,-1);body.addView(canvas,-1,row*4);
        Button stop=new Button(owner);stop.setText("STOP");stop.setTextColor(Color.WHITE);
        stop.setBackgroundColor(0xff982648);stop.setOnClickListener(v->host.close("stop"));body.addView(stop,-1,dp(52));
        panel.setContentView(body);panel.show();panel.getWindow().setLayout(-1,-2);
        c.live.sampleEvents(true);
        // Initial placement belongs to the generator, not the agent.
        later(150,()->{
            int initial=8*row;
            sheet.scrollTo(0,initial);
            later(245,()->{
                if(sheet.getScrollY()!=initial||sheet.getHeight()!=4*row){host.close("bounds");return;}
                for(int i=0;i<24;i++){
                    TextView t=(TextView)list.getChildAt(i);
                    if(t.getLayout()==null||t.getLayout().getEllipsisCount(0)!=0){host.close("truncated");return;}
                }
                begin=now();timing=new RunTiming(begin);
                if(mixed())checkMixed();else observe();
            });
        });
        ui.postDelayed(()->{if(!closed)host.close("timeout");},73500);
    }
    // Exercise the same scanner that handles mixed navigation and
    // reading after a search. No action or picture is sent by this probe.
    private void checkMixed(){
        final Live.Run probe=new Live.Run("Open Zaalgids en vergelijk de zalen.",false,true,now(),true);
        if(probe.reading||filters.getScrollX()!=0||!filters.canScrollHorizontally(1)){fail(3);return;}
        scans++;phase(RunTiming.SCAN);
        pending=LiveScreen.inspect(c,apps,0,probe,false,"",false,true,1,(s,error)->{
            if(closed)return;
            pending=null;phase(RunTiming.CORE);
            try{
                if(!focus()){host.close("hidden");return;}
                if(error!=null||s==null||s.window!=c.targetId||!s.bounds.equals(c.targetBounds)||
                   !s.pkg.equals(apps[0].pkg)||!s.masks.isEmpty()||s.horizontalSurfaces!=1||
                   s.pageBarrier()!=0||!s.canScroll("Omhoog")||!s.canScroll("Omlaag")){fail(3);return;}
                window=s.window;
                for(LiveScreen.Hit h:s.hits){
                    if(!"scroll".equals(h.option.type))continue;
                    if(!inSheet(h)||origin!=null&&!ScrollPath.sameSurface(origin,h)){fail(3);return;}
                    origin=h;
                }
                if(guardProbe)startGuardProbe(probe);else observe();
            }catch(RuntimeException errorReading){host.close("read_error");}
        });
    }
    // The title belongs to our own test dialog and is outside the generated
    // table. No image, action or model request until the real Android tree
    // has failed closed, then passed the same two-scan gate as Live.
    private void startGuardProbe(Live.Run probe){
        title.setText("Leesproef  ·  Inloggen (test)");
        later(100,()->guardScan(probe,new LiveScreen.Recheck(),0,now()));
    }
    private void guardScan(Live.Run probe,LiveScreen.Recheck gate,int stage,long since){
        if(!focus()||gate.expired()||window!=c.targetId||step!=0||model!=0||shared){fail(14);return;}
        scans++;phase(RunTiming.SCAN);
        pending=LiveScreen.inspect(c,apps,0,probe,false,"",false,true,1,true,(s,error)->{
            if(closed)return;
            pending=null;phase(RunTiming.CORE);
            try{
                if(!focus()||window!=c.targetId||c.window(false,apps[0].pkg,true)==null){fail(2);return;}
                int delay;
                if(stage==0){
                    if(s!=null||LiveScreen.privacyIssue(error)!=RunSignals.VIEW_TEXT){fail(14);return;}
                    delay=gate.rejected(error);
                    title.setText("Leesproef  ·  24 zalen");
                }else{
                    if(error!=null||s==null||s.window!=window||!s.bounds.equals(c.targetBounds)||
                       !s.pkg.equals(apps[0].pkg)||!s.masks.isEmpty()){fail(14);return;}
                    delay=gate.clean(s);
                }
                if(stage<2&&delay>0){later(delay,()->guardScan(probe,gate,stage+1,since));return;}
                if(stage!=2||delay!=0||step!=0||model!=0||shared){fail(14);return;}
                guardMillis=now()-since;
                observe();
            }catch(RuntimeException problem){host.close("read_error");}
        });
    }
    long guardMillis(){return guardMillis;}
    void event(AccessibilityEvent e){
        if(closed||window<0||e.getWindowId()!=window||e.getEventType()!=AccessibilityEvent.TYPE_VIEW_SCROLLED||
           e.getPackageName()==null||!apps[0].pkg.contentEquals(e.getPackageName()))return;
        revision++;events++;motion.event(e);pacer.event(e);
    }
    int size(){return count;}
    void close(){
        closed=true;run.stop();ui.removeCallbacksAndMessages(null);motion.clear();pacer.clear();
        if(pending!=null)pending.cancel(true);pending=null;
        if(c!=null)c.live.sampleEvents(false);
        if(shared&&timing!=null){
            long end=now();
            if(verified)ModelLink.signal(end-begin,0,RunSignals.ARRIVED);
            ModelLink.measure(verified?"proef-gelukt":"proef-gestopt",step,end-begin,model,scans,timing.values(end));
        }
        if(panel!=null){try{panel.dismiss();}catch(RuntimeException ignored){}panel=null;}
    }
    private void phase(int code){if(timing!=null)timing.enter(code,now());}
    private void later(int ms,Runnable task){
        phase(RunTiming.APP);
        ui.postDelayed(()->{
            if(closed)return;
            if(!focus()){host.close("hidden");return;}
            try{task.run();}catch(RuntimeException error){host.close("unavailable");}
        },ms);
    }
    private interface Callback{void ready(LiveScreen s);}
    private void inspect(Callback cb){
        if(!focus()){host.close("hidden");return;}
        int stamp=revision;
        scans++;phase(RunTiming.SCAN);
        motion.beforeScan(LiveScreen.worker);
        pending=LiveScreen.inspect(c,apps,0,run,false,"",false,true,misses>0||scans==1?1:0,(s,error)->{
            if(closed)return;
            pending=null;phase(RunTiming.CORE);
            try{
                if(!focus()){host.close("hidden");return;}
                if(error!=null||s==null||revision!=stamp||motion.settling(SystemClock.uptimeMillis())&&misses<4){
                    if(++misses>6){fail(1);return;}
                    later(82,this::observe);return;
                }
                if(window<0)window=s.window;
                if(window!=s.window||window!=c.targetId||!s.bounds.equals(c.targetBounds)||
                   !s.pkg.equals(apps[0].pkg)||s.surfaces!=1||!s.masks.isEmpty()){fail(2);return;}
                if(mixed()&&(s.horizontalSurfaces!=1||filters.getScrollX()!=0||!filters.canScrollHorizontally(1))){
                    fail(3);return;
                }
                s.movement=stamp;
                for(LiveScreen.Hit h:s.hits){
                    if(!inSheet(h)||origin!=null&&!ScrollPath.sameSurface(origin,h)){fail(3);return;}
                    origin=h;
                }
                cb.ready(s);
            }catch(RuntimeException ex){host.close("read_error");}
        });
    }
    private boolean inSheet(LiveScreen.Hit h){
        Rect clip=new Rect();
        if(!canvas.getLocalVisibleRect(clip))return false;
        int[] location=new int[2];canvas.getLocationOnScreen(location);clip.offset(location[0],location[1]);
        return h!=null&&h.box!=null&&clip.contains(h.box.centerX(),h.box.centerY())&&
               h.control!=null&&h.control.getWindowId()==window&&h.control.getPackageName()!=null&&
               apps[0].pkg.contentEquals(h.control.getPackageName())&&"scroll".equals(h.option.type)&&
               (h.action==AccessibilityNodeInfo.ACTION_SCROLL_FORWARD||h.action==AccessibilityNodeInfo.ACTION_SCROLL_BACKWARD);
    }
    private void observe(){
        if(count>=25||step>12){fail(4);return;}
        inspect(s->{
            if(!s.canScroll("Omhoog")&&s.canScroll("Omlaag"))head=true;
            // Rendering of this one generated subtree is local. No crop
            // of a user window, no screen capture API and no disk output.
            phase(RunTiming.IMAGE);
            Bitmap bitmap=Bitmap.createBitmap(sheet.getWidth(),sheet.getHeight(),Bitmap.Config.ARGB_8888);
            canvas.draw(new Canvas(bitmap));
            int y=sheet.getScrollY();
            pending=LiveScreen.worker.submit(()->{
                Frames f=new Frames();
                try{
                    ByteArrayOutputStream b=new ByteArrayOutputStream();
                    if(bitmap.compress(Bitmap.CompressFormat.JPEG,90,b)&&b.size()<MediaPlan.MAX_BYTES)f.images.add(b.toByteArray());
                }finally{bitmap.recycle();}
                ui.post(()->{
                    if(closed){f.clear();return;}
                    if(!focus()||f.images.size()!=1){f.clear();host.close("render");return;}
                    inspect(next->{
                        if(!s.key().equals(next.key())||sheet.getScrollY()!=y){
                            f.clear();if(++misses>6){fail(5);return;}later(70,this::observe);return;
                        }
                        submit(next,f,y);
                    });
                });
            });
        });
    }
    private void submit(LiveScreen s,Frames f,int y){
        try{
            if(run.tick==0)run.selectReader(s.oneList());
            if(!focus()||!run.begin(run.tag(),now())){host.close("stop");return;}
            int tick=run.tick,stamp=revision;
            boolean waited=last.equals("Wacht op de app")&&previous.equals(s.key());
            JSONObject payload=s.payload(run,apps,last).put("instant",false).put("task",true).put("fastView",true);
            // The same scope selector runs in LiveAgent at the first
            // observation. Do not silently force this run down that path.
            if(!run.readPage){fail(12);return;}
            s.readPayload(payload,motion,run.coverage,waited);
            if(!shared){ModelLink.signal(0,0,RunSignals.LAB);shared=true;}
            previous=s.key();
            long sent=now();
            ModelLink.signal(sent-begin,0,RunSignals.READ);
            phase(RunTiming.DECISION);
            long[] rowlog=log[count++];
            rowlog[0]=tick;rowlog[1]=s.canScroll("Omhoog")?1:0;rowlog[2]=s.canScroll("Omlaag")?1:0;
            rowlog[3]=motion.movedIn(s)?1:0;rowlog[4]=events;rowlog[5]=scans;rowlog[6]=sent-begin;
            if(head&&y>=0&&y%(4*row)==0&&y<=20*row)reads|=1<<(y/(4*row));
            ModelLink.decide(payload,f,run.id,tick,(d,error)->{
                if(closed)return;
                try{
                    rowlog[7]=now()-sent;
                    phase(RunTiming.CORE);
                    if(!focus()){host.close("hidden");return;}
                    if(d==null||error!=null||!run.receive(run.tag(),run.id,tick,now())){fail(6);return;}
                    rowlog[8]=d.local?1:0;
                    if(!d.local)model++;
                    if(!d.allowed(run.goal,s.options,false,true)||stamp!=revision||sheet.getScrollY()!=y){fail(7);return;}
                    if(d.action.equals("wait")){
                        rowlog[9]=3;if(!run.waitMore()){fail(8);return;}
                        last="Wacht op de app";later(235,this::observe);return;
                    }
                    if(d.action.equals("ask")){rowlog[9]=5;fail(9);return;}
                    if(d.action.equals("done")){
                        rowlog[9]=4;
                        if(head&&waited&&!s.canScroll("Omlaag")&&s.canScroll("Omhoog"))seen|=1;
                        if(run.coverage.verdict(d.pages)==Live.PageVerdict.COMPLETE&&d.pages==6&&sheet.getScrollY()==20*row&&reads==63)seen|=2;
                        if(model==1&&step==7)seen|=4;
                        String a=d.text.toLowerCase(Locale.ROOT);
                        int best=a.indexOf(names.get(winner).toLowerCase(Locale.ROOT));
                        java.util.regex.Matcher value=java.util.regex.Pattern.compile("(?<![0-9])"+costs[winner]+"(?![0-9])").matcher(a);
                        int price=value.find()?value.start():-1;
                        int start=a.indexOf(names.get(0).toLowerCase(Locale.ROOT));
                        int end=a.indexOf(names.get(23).toLowerCase(Locale.ROOT));
                        if(best>=0)seen|=8;
                        if(price>=0&&best>=0&&price>best)seen|=16;
                        if(!question&&start>=0&&start>price)seen|=32;
                        if(!question&&end>=0&&end>start)seen|=64;
                        inspect(after->{if(!s.key().equals(after.key())||!focus())fail(10);else fail(seen==(question?31:127)?0:11);});
                        return;
                    }
                    if(!d.action.equals("choose")||d.index<1||d.index>s.hits.size()){fail(12);return;}
                    LiveScreen.Hit prev=s.hits.get(d.index-1);
                    rowlog[9]=prev.option.label.equals("Omlaag")?1:2;
                    later(18,()->inspect(after->{
                        if(!after.key().equals(s.key())||d.index>after.hits.size()||sheet.getScrollY()!=y){fail(13);return;}
                        LiveScreen.Hit h=after.hits.get(d.index-1);
                        if(!focus()||!prev.same(h)||!inSheet(h)||!after.fresh(h)||
                           !h.option.label.equals(head?"Omlaag":"Omhoog")||!d.allowed(run.goal,after.options,false,true)||
                           c.window(false,s.pkg,true)==null||!run.reserve(run.tag(),now(),after.key(),h.option,
                               motion.advanced(h,s.pkg,window))){fail(14);return;}
                        long before=SystemClock.uptimeMillis();
                        int scroll=PageSeek.action(h,true);
                        if(scroll==0||!h.control.performAction(scroll)){fail(15);return;}
                        step++;misses=0;run.coverage.moved(h.option.label);
                        ModelLink.signal(now()-begin,0,RunSignals.SCROLL);
                        phase(RunTiming.APP);
                        motion.arm(h,s.pkg,s.window,before);
                        last="Scroll "+h.option.label.toLowerCase(Locale.ROOT);
                        title.setText("Leesproef  ·  "+step+" scrolls");
                        pacer.arm(window,s.pkg,before,()->{if(!closed)observe();});
                    }));
                }catch(RuntimeException problem){host.close("reply_error");}
            });
        }catch(Exception e){host.close("write_error");}
        finally{f.clear();}
    }
    private void fail(int code){
        if(!closed){verified=code==0;host.readingScores(log,count,code,seen,step,model,now()-begin);}
    }
}
