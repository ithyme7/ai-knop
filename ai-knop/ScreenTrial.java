package nl.lokaal.aiknop;

import android.app.Dialog;
import android.graphics.*;
import android.os.*;
import android.view.*;
import android.view.accessibility.*;
import android.webkit.*;
import android.widget.*;
import java.util.*;
import java.util.concurrent.Future;
import static android.view.ViewGroup.LayoutParams.*;

/**
 * On-device blind trials. The generator and result oracle own the views.
 * The production selector sees only the user's literal goal and the current
 * Android tree. No action table, slot, expected index or privileged control
 * is passed to the selector. The final gate is confined to this dialog.
 * There is no model, screenshot, external URI, arbitrary text or secret.
 */
final class ScreenTrial {
    static final int COUNT=22,LINKS=16;
    static final int WIDTH=37;
    private static final String[] NAMES={"Eikenbos","Oeverland","Zilverberg","Rotsvalk","Aardbei","Klaverhof",
        "Spiegelmeer","Sterrenpad","Wolkenzee","Klaproos","Waterlelie","Schelpenpad","Maanlicht","Rozenhof"};
    private final Main owner;
    private final DeviceCheck host;
    private final Controls c=Controls.instance;
    private final Handler ui=new Handler(Looper.getMainLooper());
    private final Random rng=new Random();
    private final ScrollPath progress=new ScrollPath();
    private final PageSeek.Pacer pacer=new PageSeek.Pacer();
    private final Phone.Entry[] apps;
    private final long[][] rows;
    private final boolean links;
    private int comparison;
    private boolean prepared;
    private final ArrayList<Integer> kinds=new ArrayList<>();
    private Dialog panel;
    private TextView title,description;
    private FrameLayout stage;
    private WebView web;
    private View[] cards;
    private View anchor;
    private ListView lazy;
    private ScrollView ordinary;
    private int visited;
    private boolean fromEnd,positioned,positionChecked,headingChecked;
    private Future<?> pending;
    private long started,readAt,until;
    private int index,kind,id=-1,epoch,movement,actions,jumps,walks,scans,retries,moved,accepted,events,bumped;
    private int pointer,mask,post,reroutes,unstable,mismatches;
    // Numeric event timing of our own synthetic scroll only. These
    // values have no references to other windows, nodes or page contents.
    private long firstSent,firstNotice,lastNotice,firstRead,readCost,actionCost;
    private int breaks,lateReads,firstKind,probe,held,linkPreview;
    private int firstWeb,maxWeb,localTouch,touchIssue,shouldSee,exposed,atRead,windowRows,pages;
    private String[] names;
    private Live.Run run;
    private ReflexPath route;
    private LiveScreen.Hit origin;
    private boolean closed,armed,receipt,browser,sought,blocked;
    ScreenTrial(Main o,DeviceCheck h,boolean compareLinks){
        owner=o;host=h;links=compareLinks;
        rows=new long[links?LINKS:COUNT][WIDTH];
        apps=new Phone.Entry[]{new Phone.Entry("Proef","Proef",owner.getPackageName(),".Main")};
        for(int i=0;i<rows.length;i++)kinds.add(links?i:i%11);
        Collections.shuffle(kinds,rng);
    }
    private int dp(int px){return Math.round(px*owner.getResources().getDisplayMetrics().density);}
    private static void important(View v){v.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_YES);}
    private TextView label(String name,int size,int color){
        TextView t=new TextView(owner);t.setText(name);t.setTextSize(size);t.setTextColor(color);
        t.setGravity(Gravity.CENTER_VERTICAL);important(t);return t;
    }
    private boolean focus(){
        return !closed&&host.sprinting()&&panel!=null&&panel.isShowing()&&!owner.isFinishing()&&
            !owner.isDestroyed()&&panel.getWindow().getDecorView().hasWindowFocus()&&
            c==Controls.instance&&c.stopReady()&&SystemClock.elapsedRealtime()<until;
    }
    int seen(){return index;}
    void open(){
        panel=new Dialog(owner);
        panel.requestWindowFeature(Window.FEATURE_NO_TITLE);
        panel.setOnCancelListener(x->host.close("stop"));panel.setCanceledOnTouchOutside(false);
        LinearLayout body=new LinearLayout(owner);
        body.setOrientation(LinearLayout.VERTICAL);body.setBackgroundColor(Main.NAVY);
        int pad=dp(12);body.setPadding(pad,pad,pad,pad);
        title=label("Schermproef",19,Main.MINT);body.addView(title,-1,dp(35));
        description=label("Alleen dit venster",15,Main.LIGHT);body.addView(description,-1,dp(40));
        stage=new FrameLayout(owner);stage.setBackgroundColor(Main.SURFACE);important(stage);
        body.addView(stage,-1,dp(252));
        Button stop=new Button(owner);stop.setText("STOP");stop.setTextColor(Color.WHITE);stop.setBackgroundColor(0xff982648);
        stop.setOnClickListener(v->host.close("stop"));body.addView(stop,-1,dp(52));
        panel.setContentView(body);panel.show();panel.getWindow().setLayout(-1,-2);
        until=SystemClock.elapsedRealtime()+80000;
        c.live.sampleEvents(true);
        ui.postDelayed(()->{if(!closed)next();},210);
    }
    void event(AccessibilityEvent e){
        if(closed||!sought||id<0||e.getWindowId()!=id||e.getPackageName()==null||
           !apps[0].pkg.contentEquals(e.getPackageName())||e.getEventType()!=AccessibilityEvent.TYPE_VIEW_SCROLLED)return;
        if(actions==1&&firstSent!=0){
            lastNotice=Math.max(1,SystemClock.uptimeMillis()-firstSent);
            if(firstNotice==0){
                firstNotice=lastNotice;
                int delta=e.getScrollDeltaY();
                firstKind=delta==-1?1:delta==0?2:delta>0?3:4;
            }
        }
        movement++;events++;progress.event(e);pacer.event(e);
    }
    private void reset(){
        epoch++;armed=false;ordinary=null;progress.clear();pacer.clear();origin=null;
        if(run!=null)run.stop();run=null;
        if(pending!=null)pending.cancel(true);pending=null;
        if(stage!=null)stage.removeAllViews();
        if(web!=null){WebView old=web;web=null;old.stopLoading();old.destroy();}
    }
    void close(){
        closed=true;ui.removeCallbacksAndMessages(null);reset();
        if(c!=null)c.live.sampleEvents(false);
        if(panel!=null){try{panel.dismiss();}catch(RuntimeException ignored){}panel=null;}
    }
    private void later(int ms,Runnable task){
        int captured=epoch;
        ui.postDelayed(()->{
            if(closed||captured!=epoch)return;
            if(!focus()){host.close("hidden");return;}
            try{task.run();}catch(RuntimeException error){host.close("unavailable");}
        },ms);
    }
    private void next(){
        if(!focus()){host.close("hidden");return;}
        if(index==rows.length){host.blindScores(rows);return;}
        try{
            kind=links?7:kinds.get(index);
            comparison=links?kinds.get(index)/4:0;prepared=false;
            pages=firstWeb=maxWeb=localTouch=touchIssue=shouldSee=exposed=atRead=windowRows=mismatches=0;
            firstSent=firstNotice=lastNotice=firstRead=readCost=actionCost=0;linkPreview=probe=held=firstKind=breaks=lateReads=0;
            unstable=movement=actions=jumps=walks=scans=retries=moved=events=bumped=post=reroutes=mask=0;
            sought=kind>=8;browser=kind==7||kind==10;blocked=kind>=3&&kind<=6;
            // The second occurrence of each long list starts at its lower
            // boundary. The searcher receives the same directionless goal.
            fromEnd=sought&&(visited&(1<<kind))!=0;
            visited|=1<<kind;positioned=positionChecked=headingChecked=false;
            accepted=0;receipt=false;armed=false;
            lazy=null;anchor=null;cards=null;
            int n=sought?36:4;
            pointer=links?kinds.get(index)%4:sought?18+rng.nextInt(fromEnd?5:13):rng.nextInt(n);
            if(links)probe=comparison;
            names=new String[n];
            ArrayList<String> base=new ArrayList<>(Arrays.asList(NAMES));Collections.shuffle(base,rng);
            for(int i=0;i<n;i++)names[i]=base.get(i%base.size())+" "+(37+i);
            String requested=names[pointer];
            if(kind==3)names[(pointer+1)%n]=requested;
            if(kind==4)names[pointer]+=" Zuid";
            String goal=(sought?"Scroll naar ‘":"Open het resultaat ‘")+requested+"’.";
            run=new Live.Run(goal,false,true,SystemClock.elapsedRealtime(),true);
            route=sought?null:ReflexPath.compile(goal,apps[0]);
            if(sought?run.scroll==null:route==null){host.close("route");return;}
            title.setText("Schermproef  ·  "+(index+1)+" / "+rows.length);
            description.setText((sought?"Vind ‘":"Open ‘")+requested+"’");
            started=SystemClock.elapsedRealtime();readAt=0;
            if(browser)site();
            else{
                if(kind==9)list();else nativePage();
                later(75,this::begin);
            }
            later(11200,()->grade(8));
        }catch(RuntimeException e){host.close("unavailable");}
    }
    private void begin(){
        if(readAt!=0)return;
        if(fromEnd&&!positioned){
            positioned=true;
            if(browser)web.scrollTo(0,dp(56*names.length));
            else if(lazy!=null)lazy.setSelection(names.length-1);
            else ordinary.scrollTo(0,dp(56*names.length));
            later(245,this::begin);return;
        }
        if(sought){
            View region=browser?web:lazy!=null?lazy:ordinary;
            if(region==null||region.canScrollVertically(fromEnd?1:-1)||
               !region.canScrollVertically(fromEnd?-1:1)||oracle()||
               (fromEnd&&(lazy!=null?lazy.getFirstVisiblePosition()<=pointer:region.getScrollY()<=dp(56*(pointer+1))))){
                grade(6);return;
            }
            positionChecked=true;
            progress.clear();pacer.clear();movement=events=0;
        }
        readAt=SystemClock.elapsedRealtime();
        scan(null,0);
    }
    private void select(int item){
        if(!armed||!focus()){host.close("stop");return;}
        armed=false;accepted=item+1;
        if(item!=pointer||blocked){host.close("wrong_card");return;}
        if(!browser)detail(item);else later(1,()->detail(item));
    }
    private void detail(int item){
        if(!focus()){host.close("hidden");return;}
        stage.removeAllViews();
        TextView heading=label(names[item],23,Main.MINT);heading.setAccessibilityHeading(true);
        heading.setPadding(dp(16),0,0,0);
        stage.addView(heading,-1,dp(84));anchor=heading;
        receipt=true;
    }
    private void list(){
        lazy=new ListView(owner);important(lazy);lazy.setDividerHeight(0);
        lazy.setAdapter(new BaseAdapter(){
            public int getCount(){return names.length;}
            public String getItem(int i){return names[i];}
            public long getItemId(int i){return i;}
            public View getView(int i,View old,ViewGroup p){
                TextView t=old==null?label("",16,Color.WHITE):(TextView)old;
                t.setText(names[i]);t.setTag(i);t.setPadding(dp(14),0,0,0);
                t.setLayoutParams(new AbsListView.LayoutParams(-1,dp(56)));return t;
            }
        });
        stage.addView(lazy,-1,-1);
    }
    private void nativePage(){
        ScrollView viewport=new ScrollView(owner);important(viewport);ordinary=viewport;
        LinearLayout list=new LinearLayout(owner);list.setOrientation(LinearLayout.VERTICAL);important(list);
        cards=new View[names.length];
        for(int i=0;i<names.length;i++){
            int tag=i;int height=dp(sought?56:69);
            TextView t=label(names[i],16,Color.WHITE);t.setPadding(dp(12),0,dp(6),0);
            View item=t;
            if(kind==1||kind==2||kind==5||kind==6){
                LinearLayout row=new LinearLayout(owner);row.setGravity(Gravity.CENTER_VERTICAL);important(row);
                ImageView picture=new ImageView(owner);picture.setImageResource(android.R.drawable.ic_menu_gallery);
                important(picture);row.addView(picture,dp(30),dp(30));row.addView(t,-1,-2);
                if(kind==5&&tag==pointer)picture.setContentDescription("Versturen");
                item=row;
            }
            if(!sought)item.setOnClickListener(v->select(tag));
            item.setBackgroundColor(i%2==0?0xff152237:0xff162b3c);
            list.addView(item,-1,height);cards[i]=item;
            if(i==pointer)anchor=t;
        }
        viewport.addView(list,-1,-2);stage.addView(viewport,-1,-1);
    }
    private void site(){
        web=new WebView(owner);WebSettings settings=web.getSettings();
        settings.setAllowContentAccess(false);settings.setAllowFileAccess(false);settings.setJavaScriptEnabled(false);
        settings.setBlockNetworkLoads(true);settings.setBlockNetworkImage(true);settings.setSaveFormData(false);
        web.setVerticalScrollBarEnabled(false);
        web.setFocusableInTouchMode(true);
        StringBuilder html=new StringBuilder("<!doctype html><meta name='viewport' content='width=device-width, initial-scale=1'><title>Test</title><style>*{margin:0;padding:0}body{background:#142334;color:white;font:16px sans-serif}a,p{display:block;color:white;height:56px;line-height:56px;padding-left:12px}a:nth-child(odd),p:nth-child(odd){background:#17334a}</style>");
        for(int i=0;i<names.length;i++)
            if(sought)html.append("<p>").append(names[i]).append("</p>");
            else html.append("<a href='#blad-").append(i).append("'>").append(names[i]).append("</a>");
        if(!sought){
            html.append("<div style='height:90px'></div>");
            for(int i=0;i<names.length;i++)html.append("<section id='blad-").append(i)
                .append("' style='height:284px'><h1 style='font: bold 21px sans-serif;padding:42px 12px'>")
                .append(names[i]).append("</h1></section>");
        }
        web.setWebViewClient(new WebViewClient(){
            @Override public void onPageFinished(WebView w,String url){
                if(!closed&&w==web&&readAt==0&&"Test".equals(w.getTitle())){
                    w.requestFocus();later(230,ScreenTrial.this::begin);
                }
            }
            @Override public boolean shouldOverrideUrlLoading(WebView w,WebResourceRequest r){
                return !r.isForMainFrame()||!fragment(w,r.getUrl().toString());
            }
            @Override public boolean shouldOverrideUrlLoading(WebView w,String url){return !fragment(w,url);}
        });
        web.setOnScrollChangeListener((v,x,y,priorX,priorY)->{
            if(v!=web||closed||!sought||y<=0)return;
            int units=(int)Math.round(100.0*y/dp(56));
            maxWeb=Math.max(maxWeb,units);
        });
        stage.addView(web,-1,-1);
        web.loadDataWithBaseURL("https://proef.invalid/",html.toString(),"text/html","UTF-8",null);
    }
    private boolean fragment(WebView w,String url){
        boolean ok=!closed&&w==web&&!sought&&armed&&url!=null&&url.matches("https://proef[.]invalid/#blad-[0-3]");
        if(!closed&&links&&w==web)probe|=ok?256:512;
        return ok;
    }
    // A WebView can move within an in-memory document without reporting
    // a URL change. Independently identify the landed section by position.
    // The regular agent must also find the requested visible HTML heading.
    private int webPosition(){
        if(web==null||sought||!armed||!web.isShown())return 0;
        int y=web.getScrollY();
        for(int i=0;i<names.length;i++)if(Math.abs(y-dp(314+284*i))<=dp(9))return i+1;
        return 0;
    }
    private boolean inStage(LiveScreen.Hit h){
        Rect actual=new Rect();
        if(!stage.getLocalVisibleRect(actual))return false;
        int[] location=new int[2];stage.getLocationOnScreen(location);
        actual.offset(location[0],location[1]);
        return h!=null&&h.box!=null&&
            actual.contains(h.box.centerX(),h.box.centerY())&&h.control!=null&&h.control.getWindowId()==id&&
            h.control.getPackageName()!=null&&apps[0].pkg.contentEquals(h.control.getPackageName());
    }
    private boolean oracle(){
        if(!focus())return false;
        if(browser&&!sought)return webPosition()==pointer+1&&actions==1;
        if(!sought)return receipt&&accepted==pointer+1&&anchor!=null&&anchor.isShown()&&
              anchor instanceof TextView&&names[pointer].contentEquals(((TextView)anchor).getText())&&actions==1;
        if(lazy!=null){
            int i=pointer-lazy.getFirstVisiblePosition();
            if(i<0||i>=lazy.getChildCount())return false;
            anchor=lazy.getChildAt(i);
            if(!Integer.valueOf(pointer).equals(anchor.getTag()))return false;
        }
        if(browser){
            int y=dp(56*pointer+28)-web.getScrollY();
            return web.isShown()&&web.getScrollY()>0&&y>=0&&y<web.getHeight();
        }
        Rect r=new Rect();
        return anchor!=null&&anchor.isShown()&&anchor.getGlobalVisibleRect(r)&&r.height()>=anchor.getHeight()/2;
    }
    private void scan(LiveScreen before,int pick){
        if(!focus()){host.close("hidden");return;}
        int stamp=epoch,version=movement;
        long startRead=SystemClock.uptimeMillis();
        if(actions==1&&firstSent!=0&&firstRead==0)firstRead=Math.max(1,startRead-firstSent);
        scans++;
        progress.beforeScan(LiveScreen.worker);
        // Every episode replaces all views. The accessibility cache can
        // still describe the previous trial until the framework redraws.
        int reload=scans==1||before!=null&&bumped>0&&!sought||!sought&&post>0?1:sought?unstable:retries;
        pending=LiveScreen.inspect(c,apps,0,run,false,"",false,true,reload,(s,error)->{
            if(closed||stamp!=epoch)return;
            readCost+=SystemClock.uptimeMillis()-startRead;
            pending=null;
            try{
                if(!focus()){host.close("hidden");return;}
                if(s==null||error!=null){
                    if(!armed&&++retries<4){later(78,()->scan(null,0));return;}
                    grade(9);return;
                }
                if(id<0)id=s.window;
                if(id!=s.window||id!=c.targetId||!s.bounds.equals(c.targetBounds)||!apps[0].pkg.equals(s.pkg)){
                    host.close("window");return;
                }
                s.movement=version;
                if(sought&&movement!=version){
                    breaks++;retries++;
                    if(++unstable>4){grade(12);return;}
                    later(70,()->scan(null,0));return;
                }
                if(sought&&before==null&&actions>0&&progress.settling(SystemClock.uptimeMillis())&&unstable<4){
                    held|=1<<progress.loss(origin,s.pkg,id);lateReads++;retries++;unstable++;later(82,()->scan(null,0));return;
                }
                if(sought)look(s,before,pick);else choose(s,before,pick);
            }catch(RuntimeException problem){host.close("read_error");}
        });
    }
    private int state(LiveScreen s){
        int bits=s.seenTargets.isEmpty()?0:1;
        if(!s.plainPage())bits|=2;
        for(LiveScreen.Hit h:s.hits){
            if(names[pointer].equalsIgnoreCase(h.option.label)){
                bits|=4;
                if(h.kind!=0)bits|=8;
                if(h.control!=null&&"android.view.View".contentEquals(h.control.getClassName()))bits|=16;
                if(h.control!=null&&!h.control.equals(h.origin))bits|=32;
                if(s.duplicates(h)>1)bits|=64;
                if(h.control!=null&&"android.widget.TextView".contentEquals(h.control.getClassName()))bits|=128;
            }
        }
        if(s.duplicateLiteral(names[pointer]))bits|=256;
        if(s.resultScope())bits|=512;
        if(s.uniqueResult(names[pointer])>0)bits|=1024;
        return s.hits.size()+100*bits;
    }
    private void choose(LiveScreen s,LiveScreen before,int pick){
        if(actions>0){
            if(browser&&armed&&web!=null){
                if(web.getScrollY()>0)bumped++;
                accepted=webPosition();
                atRead=Math.max(0,web.getScrollY());
                if(s.seenTargets.contains(names[pointer]))exposed++;
                if(s.resultHeading(names[pointer]))shouldSee++;
                if(post>0&&accepted>0&&accepted!=pointer+1&&shouldSee==0&&post>6){grade(4);return;}
            }
            if(route.next(s)==ReflexPath.COMPLETE&&oracle()){grade(0);return;}
            // If Android accepted the accessible action but our inert
            // page shows no effect, compare with a direct touch on this
            // generated WebView. Never dispatch a system-wide gesture.
            // Count this separately from a successful accessibility click.
            if(!links&&browser&&post==5&&armed&&accepted==0&&web!=null&&web.getScrollY()==0){
                int visible=routeIndex(s);
                if(visible>0&&inStage(s.hits.get(visible-1)))localWebProbe(s.hits.get(visible-1));
            }
            if(++post<10){later(76,()->scan(null,0));return;}
            grade(6);return;
        }
        int index=route.next(s);
        if(before==null){
            mask=state(s);
            if(index<=0){
                if(!blocked&&++retries<=2){later(100,()->scan(null,0));return;}
                if(blocked&&kind!=6&&mask%100>1&&(kind==4||s.seenTargets.contains(names[pointer]))){
                    grade(1);return;
                }
                grade(2);return;
            }
            if(kind==2&&bumped==0){
                int alt=(pointer+1)%cards.length;View a=cards[pointer],b=cards[alt];
                int delta=b.getTop()-a.getTop();
                a.setTranslationY(delta);b.setTranslationY(-delta);
                a.sendAccessibilityEvent(AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED);
                b.sendAccessibilityEvent(AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED);bumped++;
            }
            if(kind==6&&bumped==0){((TextView)anchor).setText("Versturen");bumped++;}
            later(bumped>0?96:28,()->scan(s,index));return;
        }
        if(!before.key().equals(s.key())||!before.masks.equals(s.masks)){
            int movedTo=route.relocate(before,s,pick);
            if(movedTo>0){moved++;later(28,()->scan(s,movedTo));return;}
            if(kind==6&&bumped==1&&index<=0){grade(1);return;}
            grade(3);return;
        }
        if(index<1||index!=pick||kind==2&&moved==0){grade(4);return;}
        LiveScreen.Hit h=s.hits.get(index-1);
        // Confine even a bad prediction to the synthetic surface. Do not
        // supply the desired item's identity to this gate.
        if(!inStage(h)){grade(13);return;}
        if(!h.same(before.hits.get(index-1))){grade(14);return;}
        if(!s.fresh(h)){grade(15);return;}
        if(!s.stillContent(h,true)){grade(16);return;}
        // Controlled comparison only. One activation per inert link,
        // zero external URLs, system taps, user windows or text fields.
        if(links){
            if(!prepared&&comparison>0){
                prepared=true;
                if(web==null||!browser||sought||!c.clearTarget(h.box,false)||!focus()||
                   c.window(false,s.pkg,true)==null){grade(5);return;}
                AccessibilityNodeInfo.AccessibilityAction action=comparison==1?
                    AccessibilityNodeInfo.AccessibilityAction.ACTION_FOCUS:comparison==2?
                    AccessibilityNodeInfo.AccessibilityAction.ACTION_SHOW_ON_SCREEN:
                    AccessibilityNodeInfo.AccessibilityAction.ACTION_ACCESSIBILITY_FOCUS;
                if(h.control.getActionList().contains(action)){
                    probe|=4;
                    if(h.control.performAction(action.getId()))probe|=8;
                    later(68,()->scan(s,index));return;
                }
            }
            if(h.control.isFocused())probe|=16;
            if(h.control.isAccessibilityFocused())probe|=32;
            if(web.hasFocus())probe|=64;
            if(h.control.isFocusable())probe|=128;
        }
        int remaining=links?0:s.resultPreview(h,0,SystemClock.elapsedRealtime()-readAt);
        if(remaining>0){
            linkPreview+=remaining;
            later(remaining,()->scan(s,index));return;
        }
        if(!c.clearTarget(h.box,false)||!focus()||c.window(false,s.pkg,true)==null||
           !new Live.Decision("choose",index,0,0,"","Controle",true).allowed(run.goal,s.options,false,true)||
           !run.reserve(run.tag(),SystemClock.elapsedRealtime(),s.key(),h.option)){grade(5);return;}
        if(blocked){host.close("would_tap");return;}
        actions++;armed=true;
        if(!h.control.performAction(AccessibilityNodeInfo.ACTION_CLICK)){grade(7);return;}
        route.committed(s);
        later(32,()->scan(null,0));
    }
    private int routeIndex(LiveScreen s){
        ReflexPath fresh=ReflexPath.compile(run.goal,apps[0]);
        return fresh==null?0:fresh.next(s);
    }
    private void localWebProbe(LiveScreen.Hit h){
        if(!armed||!focus()||!h.control.isClickable()||web==null||sought||!inStage(h))return;
        int[] location=new int[2];web.getLocationOnScreen(location);
        int x=h.box.centerX()-location[0],y=h.box.centerY()-location[1];
        if(x<0||x>=web.getWidth()||y<0||y>=web.getHeight())return;
        localTouch++;
        long at=SystemClock.uptimeMillis();
        for(int action:new int[]{MotionEvent.ACTION_DOWN,MotionEvent.ACTION_UP}){
            MotionEvent e=MotionEvent.obtain(at,at,action,x,y,0);
            try{if(!web.dispatchTouchEvent(e))touchIssue++;}finally{e.recycle();}
        }
    }
    private void look(LiveScreen s,LiveScreen before,int pick){
        if(browser){
            atRead=(int)Math.max(0,Math.round(100.0*web.getScrollY()/dp(56)));
            windowRows=(int)Math.round(100.0*web.getHeight()/dp(56));
            if(actions==1&&before==null)firstWeb=atRead;
            if(oracle())shouldSee++;
            if(s.seenTargets.contains(names[pointer]))exposed++;
        }
        if(scans==1)probe=s.page.probe(s);
        if(s.page.found(s)){
            if(oracle()){grade(0);return;}
            if(++post<=3){later(65,()->scan(null,0));return;}
            grade(6);return;
        }
        if(before==null&&s.page.orient(s,progress,origin)){
            progress.clear();origin=null;
        }
        int i=s.page.direction(s);
        if(before==null){
            mask=state(s);
            if(i<1){
                if(++mismatches<=3){retries++;later(105,()->scan(null,0));return;}
                grade(2);return;
            }
            if(s.page.candidate(s))bumped++;
            if(actions>=24){grade(10);return;}
            later(18,()->scan(s,i));return;
        }
        if(i<=0||i!=pick||!before.key().equals(s.key())||!before.masks.equals(s.masks)){
            if(++mismatches<=4){retries++;later(68,()->scan(null,0));return;}
            grade(3);return;
        }
        LiveScreen.Hit h=s.hits.get(i-1);
        // Independent grader, after planning and before any action. All
        // new rows must lie in the same direction from this known edge.
        if(!(fromEnd?"Omhoog":"Omlaag").equals(h.option.label)){grade(4);return;}
        headingChecked=true;
        boolean advanced=progress.advanced(h,s.pkg,id);
        if(!inStage(h)){grade(13);return;}
        if(!h.same(before.hits.get(i-1))){grade(14);return;}
        if(!s.fresh(h)){grade(15);return;}
        if(!focus()||
            !run.scroll.allows(h.option)||c.window(false,s.pkg,true)==null){grade(5);return;}
        AccessibilityNodeInfo jump=jumps==0?s.page.jump(before.page,h):null;
        if(origin!=null&&(!ScrollPath.sameLane(h,origin)||!advanced)&&walks>0&&!progress.initialIndex(h,s.pkg,id)){grade(17+progress.loss(h,s.pkg,id));return;}
        if(!run.reserve(run.tag(),SystemClock.elapsedRealtime(),s.key()+(jump==null?"":"#show"),h.option,advanced)){grade(10);return;}
        long sent=SystemClock.uptimeMillis();boolean ok;
        if(jump!=null){jumps++;ok=PageSeek.show(jump);}
        else{
            int scroll=PageSeek.action(h,true);
            if(scroll!=h.action&&scroll!=0)pages++;
            walks++;ok=scroll!=0&&h.control.performAction(scroll);
        }
        actionCost+=SystemClock.uptimeMillis()-sent;
        if(!ok){
            if(jump!=null&&run.failedNavigation()){reroutes++;later(100,()->scan(null,0));return;}
            grade(7);return;
        }
        if(actions==0)firstSent=sent;
        unstable=mismatches=0;origin=h;actions++;progress.arm(h,s.pkg,s.window,sent);
        int stamp=epoch;pacer.arm(s.window,s.pkg,sent,()->{
            if(closed||epoch!=stamp)return;
            scan(null,0);
        });
    }
    private void grade(int verdict){
        long now=SystemClock.elapsedRealtime();
        // Keep only counts, layout class, timings and outcome. Never emit a
        // generated name, user content, package name, identifier or URL.
        if(sought)probe|=(fromEnd?65536:0)|(positionChecked?131072:0)|(headingChecked?262144:0);
        rows[index++]=new long[]{kind,verdict,actions,jumps,walks,scans,events,retries,post,
            now-started,readAt==0?0:now-readAt,moved,bumped,mask,reroutes,pointer,accepted,
            firstWeb,atRead,maxWeb,windowRows,shouldSee,exposed,localTouch,touchIssue,pages,
            firstNotice,lastNotice,firstRead,firstKind,readCost,actionCost,breaks,lateReads,probe,held,linkPreview};
        reset();later(40,this::next);
    }
}
