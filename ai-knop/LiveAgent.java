package nl.lokaal.aiknop;
import android.accessibilityservice.AccessibilityService;
import android.accessibilityservice.AccessibilityServiceInfo;
import android.content.*;
import android.content.pm.*;
import android.graphics.Rect;
import android.os.*;
import android.view.accessibility.*;
import java.util.*;
import java.util.concurrent.Future;
import org.json.*;
import static nl.lokaal.aiknop.Controls.*;
import static nl.lokaal.aiknop.RunTiming.*;

/** The UI thread owns each transition. A delayed task carries a token for the
 * exact run and interval between pauses. No reply is an Android command. */
final class LiveAgent {
    private final Controls c;
    private final Handler ui=new Handler(Looper.getMainLooper());
    private final ReceiptClock receiptClock=new ReceiptClock();
    private Live.Run run;
    // A grant belongs to one run object, not to an app, a link or the
    // instructions sent to the model. The same run can cross app boundaries.
    private Live.Run approvedTask;
    private BrowserSearch.Plan webPlan;
    private boolean withoutImageButton;
    private ReflexPath path;
    private boolean pathStep,hintStep;
    private MenuMemory menus;
    private int draftApp=-1;
    private boolean createdNote;
    private Live.Prior prior;
    private String guidance="";
    private String progress="";
    private Phone.Entry[] apps;
    private int index;
    private LiveFast fast;
    private boolean silentFast;
    private boolean directNav,autoInspect,openedSearch,typedSearch,simpleSearch;
    private int fieldWait,recoveries,imageRetries,blockedMoves,lateReplies;
    private String question="",clarification="";
    private String checkedFact="";
    private boolean interpreted;
    private int questions;
    boolean asking(){return active()&&!question.isEmpty();}
    boolean answer(String text){
        if(!asking()||!c.stopReady()||paused())return false;
        if(!Assistant.clean(text,120)||Live.restricted(text)||text.matches("(?iu).*(?:\\d{4,}|@|https?://).*"))return false;
        if(!ModelLink.live()){report="verbinding";c.cancel("De verbinding is verbroken.");return true;}
        // The focused reply overlay and the keyboard can temporarily hide
        // or resize the application window. Release them before reading it.
        int target=c.targetId;
        signal(RunSignals.ANSWER);
        clarification=text;question="";confirm=false;previous="";pixels=null;c.draft="";
        last="De gebruiker heeft de vraag beantwoord. Beoordeel dit scherm opnieuw.";
        changing=true;
        c.layout(LIVE);if(!active())return true;
        arm=now()+160;info("Verder","Ik ga door met je opdracht.");
        delay(APP,90,()->afterAnswer(target,0));return true;
    }
    private void afterAnswer(int target,int tries){
        if(clarification.isEmpty()||!active()||c.mode!=LIVE)return;
        if(c.window(true,apps[index].pkg,true)!=null){
            if(c.targetId==target){
                ++movement;attempt=settle=0;observe();return;
            }
        }else if(tries<8){
            delay(APP,tries<3?55:125,()->afterAnswer(target,tries+1));return;
        }
        report="venster";c.cancel("Het oorspronkelijke venster is niet meer actief.");
    }
    void startApproved(String goal,Phone.Entry[] approved,boolean read,boolean imageIfNeeded){
        if(active())return;
        startApproved(goal,approved,read);
        autoInspect=directNav&&imageIfNeeded&&approved.length==1;
    }
    void startApproved(String goal,Phone.Entry[] approved,boolean read){
        if(active())return;
        start(goal,approved,false,false,read,false);
        directNav=active();
        if(directNav&&approved.length==1&&c.direct()&&!calm&&DirectAccess.task(goal,Arrays.asList(approved)))
            path=ReflexPath.compile(goal,approved[0]);
    }
    // Only the foreground Start action can supply the task grant. A typed
    // shortcut, a reply from Termux and a new follow-up never inherit it.
    void startTask(String goal,Phone.Entry[] approved,boolean vision,boolean read,Live.Prior context){
        startTask(goal,approved,vision,read,context,null,false);
    }
    void startTask(String goal,Phone.Entry[] approved,boolean vision,boolean read,Live.Prior context,BrowserSearch.Plan plan,boolean explicitNoImage){
        if(active())return;
        if(plan!=null&&(!vision||context!=null||plan.index!=BrowserSearch.destination(Arrays.asList(approved))||
            !plan.goal.equals(goal)||!plan.browser.equals(approved[plan.index].pkg))){
            c.cancel("Het zoekplan past niet bij deze opdracht.");return;
        }
        if(calm||!c.direct()||!DirectAccess.task(goal,Arrays.asList(approved))){
            c.cancel("Controleer de gekozen apps opnieuw.");return;
        }
        start(goal,approved,false,vision,read,false,null,context);
        if(!active())return;
        approvedTask=run;webPlan=plan;withoutImageButton=explicitNoImage&&!vision;
        if(context==null&&apps.length==1)path=ReflexPath.compile(goal,apps[0]);
        draftApp=DirectAccess.draftTarget(goal,Arrays.asList(apps));
        directNav=context==null;
        signal(RunSignals.ACCEPT);
    }
    // The user's existing direct-navigation choice covers navigation only.
    // It never becomes an approval to draft text or to start sharing images.
    void startNavigation(String goal,Phone.Entry[] approved,boolean read){
        if(active())return;
        if(!c.direct()||calm||!DirectAccess.task(goal,Arrays.asList(approved))){
            c.cancel("Controleer de gekozen apps opnieuw.");return;
        }
        start(goal,approved,false,true,read,false);
        directNav=active();
        if(directNav&&approved.length==1)path=ReflexPath.compile(goal,approved[0]);
    }
    private boolean routeScope(){
        return active()&&(approvedTask==run||directNav)&&c.direct()&&!lab&&!calm&&!run.watch;
    }
    private boolean scope(){
        return approvedTask!=null&&approvedTask==run&&c.direct()&&!lab&&!calm&&!run.watch;
    }
    // Only a cost hint for the planner. Never reuse this prediction as a
    // grant. At dispatch, derive the decision afresh and validate the node.
    private boolean likelyReview(LiveScreen screen,LiveScreen.Hit h){
        if(!routeScope()||!run.task)return false;
        if(screen.duplicates(h)>1)return true;
        if(screen.canBrowse(h,true))return false;
        if(run.goal.length()>1200)return false; // omit expensive estimates on long briefs
        if(covered(screen,h))return false;
        return !((directNav||c.allApps()&&prior==null&&run.vision)&&DirectAccess.navigation(run.goal,h.option));
    }
    private boolean covered(LiveScreen screen,LiveScreen.Hit h){
        boolean oneTask=scope();
        if(!oneTask&&(!directNav||!c.direct()||lab||calm||run.watch))return false;
        if(screen.duplicates(h)!=1||screen.index!=index||!apps[index].pkg.equals(screen.pkg))return false;
        switch(h.option.type){
            case "back":return screen.canGoBack();
            case "compose":return oneTask&&draftApp==index&&!createdNote&&TextCommand.compose(h.option.label)!=null;
            case "write":return oneTask&&draftApp==index&&screen.drafting;
            case "named":case "review":
                if(run.task&&routeScope()&&screen.resultButton(h)&&DirectAccess.ordinary(apps[index])&&
                   (run.vision||"named".equals(h.option.type)))return true;
                return h.control!=null&&(!h.caption.isEmpty()||!h.description.isEmpty())&&h.captionMatches(h.control)&&
                    (h.caption.isEmpty()||h.caption.equalsIgnoreCase(h.option.label))&&
                    (h.description.isEmpty()||h.description.equalsIgnoreCase(h.option.label))&&
                    DirectAccess.taskNavigation(run.goal,h.option);
            default:return false;
        }
    }
    void direct(String goal,Phone.Entry app,LiveFast local){
        if(local==null||active())return;
        start(goal,new Phone.Entry[]{app},false,false,false,false,local);
        silentFast=active()&&fast==local;
    }
    private String query="";
    private boolean fastIssued,filledOnly,checkedQuery;
    private int fastChecks,modelCalls,scans,loading,loadChecks;
    private RunTiming timing;
    private void phase(int state){
        if(timing==null)return;
        timing.enter(state,now());
        ModelLink.phase(RunTiming.signal(state));
    }
    private boolean calm;
    void calm(boolean on){if(!active())calm=on;}
    private boolean lab,spoken,confirm,ownsEvents,quiet,arriving,changing,hasShared;
    private int savedEvents,attempt,settle,movement,unchanged,idleChecks,incomplete;
    private Runnable watchJob,redraw,pageJob;
    private int loadSpins,transitionChecks;
    private final ObservationWake observationWake=new ObservationWake();
    private final ObservationWake.Slot partialSlot=new ObservationWake.Slot(),
        loadingSlot=new ObservationWake.Slot();
    private long redrawSince,redrawDue;
    private int redrawEvents;
    private long watchDue;
    private long started,lastChange,ownClick,arm,decisionSent;
    private String previous="",last="",summary="",report="";
    private int[] pixels;
    private int contentEvents;
    private long observationRevision;
    private Future<?> scanning;
    private long scanGeneration,dispatchSerial;
    private TaskCursor cursor;
    private final ScrollPath scrollPath=new ScrollPath();
    private final PageSeek.Pacer pageClock=new PageSeek.Pacer();
    private int findCount,scrollReads,readWindow=-1;
    private LiveScreen.Hit readOrigin;
    private boolean readTop,waitingAtService;
    private boolean readingAllowed(){
        return routeScope()&&prior==null&&run.task&&run.vision&&run.reading&&apps.length==1&&
            DirectAccess.ordinary(apps[0])&&index==0&&c.stopReady()&&c.mode==LIVE;
    }
    private boolean readLocation(LiveScreen s){
        if(!readingAllowed()||s.window!=readWindow)return false;
        if(s.surfaces==0)return readOrigin==null;
        if(s.surfaces>1)return true; // no options, wait for a single surface
        for(LiveScreen.Hit h:s.hits){
            if(!"scroll".equals(h.option.type)||h.control==null)return false;
            if(readOrigin==null)readOrigin=h;
            else if(!ScrollPath.sameSurface(readOrigin,h))return false;
        }
        if(!s.canScroll("Omhoog")&&s.canScroll("Omlaag")&&!s.loading()&&!s.loadingCaption())readTop=true;
        return true;
    }
    private LiveScreen.Hit findOrigin;
    private boolean seeking,findAbandoned,jumpUsed,lastJump;
    private static final int EXTRA=AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED|
       AccessibilityEvent.TYPE_VIEW_SCROLLED|AccessibilityEvent.TYPE_VIEW_CLICKED;
    LiveAgent(Controls service){c=service;}
    boolean active(){return run!=null;}
    boolean paused(){return active()&&run.paused();}
    boolean demo(){return active()&&lab;}
    private long now(){return SystemClock.elapsedRealtime();}
    private void signal(int event){if(active())ModelLink.signal(now()-started,index,event);}
    // The fixed foreground test also benchmarks the notification path.
    // A real task takes ownership if started while the dialog is closing.
    void sampleEvents(boolean on){if(!active())events(on);}
    private void events(boolean need){
        try{
            AccessibilityServiceInfo info=c.getServiceInfo();
            if(info==null)return;
            if(need&&!ownsEvents){
                savedEvents=info.eventTypes;
                info.eventTypes|=EXTRA;c.setServiceInfo(info);ownsEvents=true;
            }else if(!need&&ownsEvents){
                info.eventTypes=savedEvents;c.setServiceInfo(info);ownsEvents=false;
            }
        }catch(RuntimeException ignored){}
    }
    void start(String goal,Phone.Entry[] approved,boolean watch,boolean vision,boolean read,boolean demo){
        start(goal,approved,watch,vision,read,demo,null);
    }
    void start(String goal,Phone.Entry[] approved,boolean watch,boolean vision,boolean read,boolean demo,LiveFast local){
        start(goal,approved,watch,vision,read,demo,local,null);
    }
    void start(String goal,Phone.Entry[] approved,boolean watch,boolean vision,boolean read,boolean demo,LiveFast local,Live.Prior context){
        if(context!=null&&(demo||local!=null)){c.cancel("Controleer het vervolg in Live.");return;}
        if((local==null&&!ModelLink.live())||!c.stopReady()||!c.startWindow()||active()||approved.length<1||approved.length>3){
            c.cancel("Controleer het scherm en de koppeling.");return;
        }
        if(!GoalInput.allowed(goal)||vision&&!LiveImage.available(c)){
            c.cancel("Deze opdracht of beeldmodus is niet beschikbaar.");return;
        }
        HashSet<String> seen=new HashSet<>();
        for(Phone.Entry entry:approved){
            if(!seen.add(entry.pkg)||!Controls.allowed(entry.pkg)||Live.blocked(entry.pkg,entry.label)||
                    entry.pkg.equals(c.getPackageName())&&!demo){c.cancel("Kies een gewone app.");return;}
        }
        if(demo&&(!LiveLab.permitted(vision,goal)||watch||approved.length!=1||!approved[0].pkg.equals(c.getPackageName()))){c.cancel("Oefenscherm niet beschikbaar.");return;}
        if(local!=null){
            LiveFast proof=LiveFast.parse(goal,approved[0]);
            if(demo||vision||watch||approved.length!=1||local.app!=approved[0]||proof==null||!proof.query.equals(local.query)){
                c.cancel("Deze opdracht is veranderd. Controleer het doel opnieuw.");return;
            }
        }
        approvedTask=null;webPlan=null;withoutImageButton=false;path=null;menus=null;pathStep=hintStep=false;draftApp=-1;createdNote=false;
        prior=context;guidance=progress="";fast=local;query="";fastChecks=modelCalls=scans=loading=loadChecks=0;fastIssued=filledOnly=silentFast=directNav=false;
        apps=approved.clone();index=0;lab=demo;spoken=read;report="";autoInspect=openedSearch=typedSearch=false;
        loadSpins=transitionChecks=0;pageJob=null;
        seeking=findAbandoned=jumpUsed=lastJump=false;findCount=scrollReads=0;findOrigin=null;
        readOrigin=null;readWindow=-1;readTop=waitingAtService=false;
        checkedQuery=simpleSearch=false;fieldWait=recoveries=imageRetries=blockedMoves=questions=lateReplies=0;
        question=clarification=checkedFact="";interpreted=false;
        started=now();timing=new RunTiming(started);run=new Live.Run(goal,watch,vision,started,demo?LiveLab.longTest():local==null);
        signal(demo?RunSignals.LAB:watch?RunSignals.WATCHING:local!=null?RunSignals.DIRECT:RunSignals.BEGIN);
        previous=last=summary="";attempt=settle=movement=unchanged=idleChecks=incomplete=0;lastChange=ownClick=0;
        confirm=quiet=arriving=changing=hasShared=false;
        privacy=null;sharedBounds=null;privacyTick=-1;privacyEpisodes=0;finalReviewTick=-1;
        awaitingPage=retainedPause=retainedOnce=afterShield=false;heldUntil=0;latestGuard=0;
        c.liveBottom=false;c.layout(LIVE);
        if(!active()||c.closing)return;
        cursor=new TaskCursor(c);
        if(!cursor.attach()){c.cancel("De aanwijzer ontbreekt. Taak gestopt.");return;}
        events(true);arm=now()+(calm?260:70);
        Live.Run r=run;
        deadline(r);
        info("Start","Ik controleer het actieve venster.");
        delay(PREVIEW,calm?340:60,()->{
            if(!c.startWindow()){c.cancel("Ander startscherm. Live gestopt.");return;}
            if(fast!=null){dispatchFast();return;}
            if(run.reading){
                if(!readingAllowed()||!apps[0].pkg.equals(c.targetPackage)){
                    c.cancel("Ik kan alleen de gekozen pagina lezen met vensterbeeld.");return;
                }
                readWindow=c.targetId;
            }
            if(!run.reading&&run.scroll==null&&!lab&&!run.watch&&!calm&&prior==null&&c.direct()&&beginSearch())return;
            if(!apps[index].pkg.equals(c.targetPackage)){
                if(run.scroll!=null){c.cancel("De oorspronkelijke lijst is niet meer zichtbaar.");return;}
                if(run.watch){c.cancel("Start Meekijken boven de gekozen app.");return;}
                switchApp(index);
            }else observe();
        });
        safety(r,r.tag());
    }
    private void deadline(Live.Run r){
        ui.postDelayed(()->{
            if(run!=r)return;
            if(now()>=r.end)expire();else deadline(r);
        },Math.max(1,r.end-now()+20));
    }
    private void expire(){report="verlopen";c.cancel("De tijd voor deze taak is verstreken.");}
    private void safety(Live.Run r,int tag){
        ui.postDelayed(()->{
            if(!valid(r,tag))return;
            if(!arriving&&!changing&&c.mode==LIVE&&now()-started>900){
                if(c.window(false,apps[index].pkg,true)==null){
                    later(170,()->verifyForeground(0));
                }else if(r.waiting()&&now()-decisionSent>=1000){
                    // Reuse the foreground watchdog. No extra screenshots,
                    // timers or controls, and no refresh after STOP or pause.
                    String what=waitingAtService?"Wachten op Codex":r.readPage?"Codex leest de pagina":"Codex denkt na";
                    info("Stap "+r.turns(),what+"  ·  "+((now()-started)/1000)+" s totaal");
                }
            }
            safety(r,tag);
        },950);
    }
    // A splash window can disappear while a model reply is pending. Rebind
    // only to a validated window of this exact approved app. Changing the
    // observation number invalidates all hits from the previous window.
    private void verifyForeground(int attempt){
        if(!active()||arriving||changing||c.mode!=LIVE)return;
        String pkg=apps[index].pkg;
        if(c.window(false,pkg,true)!=null)return;
        if(c.window(true,pkg,true)!=null){
            movement++;previous="";pixels=null;lastChange=now();
            if(cursor!=null)cursor.hide();
            info("Kijken","Ik controleer het nieuwe scherm in "+apps[index].label+".");
            return;
        }
        // Android may publish neither window for a few frames. Only wait
        // during startup, never dispatch or capture while the target is gone.
        if(attempt<3&&now()-started<2300&&run.count()<=1&&c.window(true,null,true)==null){
            later(125,()->verifyForeground(attempt+1));return;
        }
        report="venster";
        c.cancel("Live gestopt. Een ander venster is actief.");
    }
    private boolean valid(Live.Run r,int tag){
        if(r==null||r!=run||!r.valid(tag,now()))return false;
        if((fast==null&&!ModelLink.live())||!c.stopReady()||lab&&!LiveLab.ready()){
            signal(RunSignals.DISABLED);c.cancel("Live gestopt. Controleer het scherm en de koppeling.");return false;
        }
        return true;
    }
    private void later(long milliseconds,Runnable work){
        if(!active())return;
        Live.Run r=run;int tag=r.tag();
        ui.postDelayed(()->{
            if(!valid(r,tag))return;
            try{work.run();}catch(RuntimeException e){c.cancel("Ik kan de stap niet meer controleren.");}
        },milliseconds);
    }
    private void delay(int state,long milliseconds,Runnable work){
        phase(state);later(milliseconds,()->{phase(CORE);work.run();});
    }
    // Only recheck the last submitted window. A retry leads to observe(),
    // never to an old callback holding an action, index or model answer.
    private int sharedIndex,sharedWindow,privacyTick,privacyEpisodes,finalReviewTick;
    private Rect sharedBounds;
    private LiveScreen.Recheck privacy;
    private boolean awaitingPage,retainedPause,retainedOnce,afterShield;
    private long heldUntil;
    private int latestGuard;
    // At most once, after a completed navigation and an exhausted soft
    // privacy recheck. Keep the approved task idle for one minute. No new
    // observations, timers for navigation, screenshots or model calls.
    private boolean holdProgress(){
        if(latestGuard!=RunSignals.VIEW_HINT&&latestGuard!=RunSignals.VIEW_TEXT||
           retainedOnce||!awaitingPage||privacy==null||!pinned()||!scope()||!visualScope()||
           run.tick==0||run.count()==0||run.waiting()||confirm||asking()||draftApp>=0||
           fast!=null||!ModelLink.canContinue(run.id))return false;
        long until=Math.min(run.end,Math.min(now()+60000,decisionSent+Live.LIMIT_MS-10000));
        if(until-now()<5000)return false;
        heldUntil=until;retainedOnce=true;
        long seconds=(until-now())/1000;
        pause("Afgeschermd. Ga terug en tik binnen "+seconds+" s op Verder.",true);
        return true;
    }
    private boolean pinned(){
        return hasShared&&routeScope()&&run.task&&c.mode==LIVE&&index==sharedIndex&&
            sharedWindow==c.targetId&&sharedBounds!=null&&sharedBounds.equals(c.targetBounds)&&
            c.window(false,apps[index].pkg,true)!=null;
    }
    private void discardDecision(){
        previous="";pixels=null;unchanged=0;scrollPath.clear();
        last="Het scherm veranderde voordat ik de stap kon uitvoeren. Beoordeel dit scherm opnieuw.";
    }
    private boolean privacyRetry(String error,boolean pendingDecision){
        boolean first=privacy==null;
        if(!pinned()||first&&(privacyEpisodes>=3||privacyTick==run.tick))return false;
        LiveScreen.Recheck check=first?new LiveScreen.Recheck():privacy;
        int ms=check.rejected(error);
        if(ms<0)return false;
        if(first){
            privacy=check;privacyEpisodes++;privacyTick=run.tick;finalReviewTick=-1;
            dropPath();
            if(pendingDecision)discardDecision();
            if(cursor!=null)cursor.hide();
            loadChecks=0;
            signal(RunSignals.VIEW_RECHECK);
            info("Controle","Ik wacht even en controleer hetzelfde venster opnieuw.");
        }
        delay(RECOVERY,ms,this::observe);return true;
    }
    private boolean privacyReady(LiveScreen s){
        if(!sameWindow(s)){
            report="venster";c.cancel("Het venster is veranderd. Live is gestopt.");return false;
        }
        int ms=privacy.clean(s);
        if(ms<0){
            report="controle";c.cancel("Ik kan dit scherm nog niet betrouwbaar controleren.");return false;
        }
        if(ms>0){delay(RECOVERY,ms,this::observe);return false;}
        privacy=null;signal(RunSignals.VIEW_SAFE);return true;
    }
    private boolean privacyWindow(){
        if(!pinned()){
            report="venster";c.cancel("Het venster is veranderd. Live is gestopt.");return false;
        }
        if(privacy.expired()){
            if(holdProgress())return false;
            report="controle";c.cancel("Ik kan dit scherm nog niet betrouwbaar controleren.");return false;
        }
        return true;
    }
    private void inspect(LiveScreen.Callback cb){inspect(false,cb);}
    private void inspect(boolean pendingDecision,LiveScreen.Callback cb){inspect(pendingDecision,null,cb);}
    private void inspect(boolean pendingDecision,Runnable validateAgain,LiveScreen.Callback cb){
        if(!active()||run.paused())return;
        Live.Run r=run;int tag=r.tag();
        if(scanning!=null)scanning.cancel(true);
        final long generation=++scanGeneration;
        final boolean checking=privacy!=null;
        if(checking&&!privacyWindow())return;
        final int position=movement;final long revision=observationRevision;phase(SCAN);
        scrollPath.beforeScan(LiveScreen.worker);
        boolean draftHere=approvedTask!=r||draftApp<0||index==draftApp;
        scanning=LiveScreen.inspect(c,apps,index,r,lab,query,draftHere,routeScope(),incomplete,checking,(s,err)->{
            if(generation!=scanGeneration||!valid(r,tag))return;
            scanning=null;phase(CORE);scans++;
            // A rejection from this scan supersedes the older reason even
            // when the recheck timer expired while traversing the window.
            if(checking&&LiveScreen.privacyIssue(err)==0&&!privacyWindow())return;
            if(err!=null){
                int cause=LiveScreen.issue(err),reason=LiveScreen.privacyIssue(err);
                boolean transientPage=cause!=0;
                // Discard the whole observation. Never send a partial tree,
                // reuse a stale image, or repeat an action to reload the page.
                discardPair();
                signal(transientPage?RunSignals.PARTIAL:RunSignals.GUARD);
                if(transientPage)signal(cause);
                else if(reason!=0){
                    latestGuard=reason;
                    signal(RunSignals.PRIVATE_VIEW);signal(reason);
                    if(reason!=RunSignals.VIEW_SECRET&&privacyRetry(err,pendingDecision))return;
                    if(holdProgress())return;
                }
                else if(LiveScreen.UNAVAILABLE.equals(err))signal(RunSignals.LOST_VIEW);
                int max=PartialRecovery.limit(cause);
                if(transientPage&&checking&&privacyRetry(err,false))return;
                boolean recoverable=cause==RunSignals.PART_NULL||cause==RunSignals.PART_CHANGED;
                int remaining=partialSlot.remaining(SystemClock.uptimeMillis());
                if(transientPage&&!checking&&!lab&&recoverable&&remaining>0&&!pendingDecision){
                    delay(RECOVERY,remaining,this::observe);return;
                }
                if(transientPage&&!checking&&incomplete<max&&!lab){
                    if(pendingDecision&&PartialRecovery.retain(cause,incomplete,routeScope(),validateAgain!=null)){
                        // No action has been reserved. Recheck the *same*
                        // original anchor, never a recovered screen index.
                        int ms=PartialRecovery.delay(incomplete++);
                        info("Controle","Ik controleer de knop opnieuw.");
                        // Even a speculative preflight counts towards the
                        // two allowed revalidations of a retained choice.
                        if(remaining>0)delay(RECOVERY,remaining+ms,validateAgain);
                        else probe(partialSlot,RECOVERY,ms,32,validateAgain);
                        return;
                    }
                    if(pendingDecision){
                        dropPath();discardDecision();
                        if(cursor!=null)cursor.hide();
                    }
                    int delay=PartialRecovery.delay(incomplete++);
                    info("Laden","Ik wacht tot de pagina klaar is.");
                    if(recoverable)probe(partialSlot,RECOVERY,delay+remaining,32,this::observe);
                    else delay(RECOVERY,delay,this::observe);
                    return;
                }
                report=transientPage?"onvolledig":"controle";c.cancel(err);return;
            }
            partialSlot.clear();
            if(s!=null){
                s.movement=position;s.observationRevision=revision;
                if(directWeb(s))s.offerResults();
                if(incomplete>0)signal(RunSignals.PART_OK);
            }
            if(checking&&!privacyReady(s))return;
            try{cb.done(s,null);}catch(RuntimeException e){c.cancel("De app reageerde anders dan verwacht.");}
        });
    }
    void event(AccessibilityEvent e){
        if(!active()||run.paused())return;
        int kind=e.getEventType();
        if(kind==AccessibilityEvent.TYPE_WINDOWS_CHANGED||kind==AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED||
            e.getWindowId()==c.targetId&&(kind&EXTRA)!=0)observationRevision++;
        if(e.getWindowId()==c.targetId&&(kind&EXTRA)!=0){
            lastChange=now();contentEvents++;
            receiptClock.event(e);pageClock.event(e);
            if(pageJob!=null&&kind==AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED){
                int wake=observationWake.event(e.getWindowId(),e.getPackageName(),e.getEventTime(),SystemClock.uptimeMillis());
                if(wake>=0){
                    signal(RunSignals.AWAKE);
                    ui.removeCallbacks(pageJob);ui.postDelayed(pageJob,wake);
                }
            }
            if(redraw!=null&&kind==AccessibilityEvent.TYPE_WINDOW_CONTENT_CHANGED&&
                    e.getEventTime()>=redrawSince&&e.getPackageName()!=null&&
                    apps[index].pkg.contentEquals(e.getPackageName())){
                // A notification can only move a fresh scan forward. It
                // never carries an action, label or target to execute.
                if(++redrawEvents==1&&lastChange+20<redrawDue){
                    ui.removeCallbacks(redraw);ui.postDelayed(redraw,20);
                }
            }
            if(redraw!=null&&kind==AccessibilityEvent.TYPE_VIEW_SCROLLED)redrawEvents=2;
            if(kind==AccessibilityEvent.TYPE_VIEW_SCROLLED&&!PhoneUI.playbackProgress(e.getClassName(),"")){
                movement++;scrollPath.event(e);
            }
            if(run.watch&&quiet&&watchJob!=null)watchAfter(310);
            if(kind==AccessibilityEvent.TYPE_VIEW_CLICKED&&!run.watch&&!lab&&!arriving&&!changing
                    &&now()-ownClick>1000&&c.mode==LIVE){
                pause("Jij nam over. Hervat als ik verder mag.");return;
            }
        }
        if(kind==AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED&&!arriving&&!changing&&c.mode==LIVE){
            CharSequence pkg=e.getPackageName();
            if(pkg!=null&&!apps[index].pkg.contentEquals(pkg)&&!c.getPackageName().contentEquals(pkg)){
                later(120,()->verifyForeground(0));
            }
        }
    }
    private void info(String phase,String msg){
        if(!active())return;
        summary=progress+msg;c.second.setText(phase);
        c.liveStatus((run.vision?"BEELD":"LIVE")+"  ·  "+summary);
    }
    private boolean directWeb(LiveScreen s){
        return webPlan!=null&&webPlan.google&&scope()&&run.vision&&run.task&&
            prior==null&&questions==0&&index==webPlan.index&&s.index==index&&
            webPlan.browser.equals(s.pkg)&&webPlan.goal.equals(run.goal);
    }
    private boolean plannedSearch(String pkg,Live.Decision decision){
        return webPlan!=null&&scope()&&run.vision&&prior==null&&questions==0&&!decision.local&&
            webPlan.permits(run.goal,pkg,index,decision.value);
    }
    private boolean beginSearch(){
        // For multiple sources the planner binds each term to its app.
        // Never submit a guessed first query before that decision.
        if(apps.length!=1)return false;
        Phone.Entry app=apps[index];
        String text=LiveFast.firstSearch(run.goal,app);
        if(text.isEmpty()||!LiveScreen.searchable(c,app.pkg,text))return false;
        if(!c.stopReady()||c.mode!=LIVE||!run.reserve(run.tag(),now(),"first",
                new Live.Choice("search","Zoeken in deze app",app.pkg))){
            c.cancel("Zoekactie gestopt.");return true;
        }
        try{
            c.startActivity(LiveScreen.searchIntent(app.pkg,text).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_NO_ANIMATION));
        }catch(RuntimeException refused){
            signal(RunSignals.REJECT);run.failedNavigation();return false;
        }
        signal(RunSignals.SEARCH);
        run.progressed(now());arriving=changing=true;ownClick=now();query=text;transitionChecks=2;
        last="Zoek ‘"+text+"’ in "+app.label;
        info("Zoeken","Ik controleer "+app.label+" en ga verder.");
        delay(APP,85,this::observe);return true;
    }
    // Some apps have no ACTION_SEARCH activity. Resolve at most one search
    // button and one empty search box from two fresh observations. Each
    // action still passes through executeChecked and the regular STOP gate.
    // Resolve only the user's literal marker on their one approved page.
    // Going out of view, an ambiguous list or missing progress hands control
    // to normal observation. No index from a previous viewport can be used.
    private boolean seekScope(){
        return run.scroll!=null&&run.task&&routeScope()&&!hasShared&&apps.length==1&&
            prior==null&&!lab&&!run.watch&&!calm&&!run.paused()&&c.stopReady()&&c.mode==LIVE;
    }
    private boolean localFind(LiveScreen s){
        seeking=false;
        if(!seekScope()||s.page==null||findAbandoned)return false;
        // Keep the existing Termux non-visual itinerary protocol available
        // for its original long-form requests.
        if(!scope()&&!run.vision&&!run.scroll.shortForm&&!s.page.candidate(s)&&findCount==0)return false;
        if(s.page.found(s)){
            if(!seekScope()||!sameWindow(s))return false;
            signal(RunSignals.FIND_CONFIRMED);
            checkedFact="‘"+run.scroll.label+"’ in beeld";
            finish(checkedFact+".",true);return true;
        }
        if(run.count()>=64||run.scroll.visible(s.options,s.seenTargets)&&!s.page.clipped(s))return false;
        if(s.page.orient(s,scrollPath,findOrigin)){
            // Reset the motion baseline, not the total operation budget.
            findCount=0;findOrigin=null;lastJump=false;scrollPath.clear();
        }
        int idx=s.page.direction(s);
        if(idx<=0)return false;
        LiveScreen.Hit h=s.hits.get(idx-1);
        if(findCount>0&&(!ScrollPath.sameLane(h,findOrigin)||!scrollPath.advanced(h,s.pkg,s.window)&&
               !(findCount==1&&scrollPath.initialIndex(h,s.pkg,s.window)))){
            // An accepted show request is not a receipt. A refused or
            // ineffective jump can fall back to one ordinary page scroll.
            if(!lastJump||!ScrollPath.sameLane(h,findOrigin))return false;
        }
        Live.Decision d=new Live.Decision("choose",idx,0,0,"","Ik zoek de titel verderop.",true);
        if(!d.allowed(run.goal,s.options,false,run.vision))return false;
        seeking=true;signal(RunSignals.FIND_LOCAL);
        info("Zoeken","Ik zoek ‘"+run.scroll.label+"’ op de pagina.");
        delay(PREVIEW,18,()->execute(s,h,d));return true;
    }
    private void waitForPage(long since){
        Live.Run r=run;int tag=r.tag();
        phase(APP);
        pageClock.arm(c.targetId,apps[index].pkg,since,()->{
            if(!valid(r,tag))return;
            phase(CORE);
            try{observe(true);}catch(RuntimeException problem){c.cancel("Ik kan de lijst niet controleren.");}
        });
    }
    private boolean localSearch(LiveScreen screen){
        if(hasShared||lab||run.watch||run.vision&&!routeScope()||calm||!directNav||!c.direct()||
                apps.length!=1||prior!=null||fast!=null||!query.isEmpty()||typedSearch)return false;
        String text=LiveFast.firstSearch(run.goal,apps[0]);
        if(text.isEmpty()){
            LiveFast direct=LiveFast.parse(run.goal,apps[0]);
            if(direct==null||direct.query.isEmpty())return false;
            text=direct.query;simpleSearch=true;
        }
        if(text.isEmpty())return false;
        int field=0,button=0;
        for(int i=0;i<screen.options.size();i++){
            Live.Choice opt=screen.options.get(i);
            if("input".equals(opt.type)){
                if(field!=0)return false;
                field=i+1;
            }else if("nav".equals(opt.type)&&opt.label.matches("(?iu)zoeken|zoek|search")){
                button=button==0?i+1:-1;
            }
        }
        if(field==0&&openedSearch){
            // A toolbar can remain visible during the keyboard animation.
            if(fieldWait<3&&last.startsWith("Tik op")){
                delay(APP,new int[]{65,120,240}[fieldWait++],this::observe);return true;
            }
            return false;
        }
        if(field==0&&button<=0)return false;
        int index=field>0?field:button;
        Live.Decision d=new Live.Decision("choose",index,0,0,field>0?text:"",
                field>0?"Ik vul de zoekterm in.":"Ik open het zoekveld.",true);
        if(!d.allowed(run.goal,screen.options,false,false)||screen.duplicates(screen.hits.get(index-1))!=1)return false;
        signal(field>0?RunSignals.LOCAL_SEARCH:RunSignals.LOCAL_TAP);
        if(field>0)typedSearch=true;else openedSearch=true;
        respond(screen,d);return true;
    }
    private void dropPath(){
        if(menus!=null){
            if(path!=null&&(hintStep||path.extra&&path.at==0))menus.discard();
            else menus.forgetPending();
        }
        hintStep=false;
        if(path!=null){
            if(path.at>0)last=path.receipt();
            if(pathStep)signal(RunSignals.DISCARD);
            signal(RunSignals.FALLBACK);path=null;
        }
        pathStep=false;
    }
    private boolean reflex(LiveScreen screen){
        if(path==null)return false;
        if(hasShared||!routeScope()||index!=0||apps.length!=1||prior!=null||run.paused()){
            dropPath();return false;
        }
        int next=path.next(screen);
        if(next==ReflexPath.WAIT){
            waitPage(path.backoff());return true;
        }
        if(next==ReflexPath.COMPLETE){
            if(!active()||!sameWindow(screen)||!c.stopReady()||c.mode!=LIVE){dropPath();return false;}
            checkedFact=path.proof();finish(checkedFact+".",true);return true;
        }
        if(next==0&&menus!=null&&c.allApps()&&screen.plainPage()){
            next=menus.suggest(screen,path.destination());
            if(next>0){hintStep=true;signal(RunSignals.LEARNED);}
        }
        if(next<=0){dropPath();return false;}
        Live.Decision d=new Live.Decision("choose",next,0,0,"","Ik volg de gevraagde route.",true);
        if(!d.allowed(run.goal,screen.options,false,run.vision)){dropPath();return false;}
        pathStep=true;signal(RunSignals.REFLEX);
        respond(screen,d);return true;
    }
    private void dispatchFast(){
        if(fast==null||fastIssued||c.mode!=LIVE||!c.stopReady())return;
        if(c.window(false,null,true)==null){c.cancel("Het startscherm is veranderd. Live gestopt.");return;}
        Phone.Entry app=apps[0];
        boolean open=fast.query.isEmpty();
        if(!open&&!LiveScreen.searchable(c,app.pkg,fast.query)){
            finish("De zoekingang van deze app is veranderd. Geef de opdracht opnieuw.",false);return;
        }
        Live.Choice action=new Live.Choice(open?"app":"search",open?app.label:"Zoeken in deze app",app.pkg);
        if(!run.reserve(run.tag(),now(),"direct",action)){c.cancel("Controleer je opdracht opnieuw.");return;}
        fastIssued=true;ownClick=now();arriving=changing=true;query=fast.query;
        if(open){
            if(!app.pkg.equals(c.targetPackage)&&!PhoneApps.start(c,app)){
                finish("De app kon niet worden geopend.",false);return;
            }
        }else{
            if(!Live.maySearch(run.goal,query)){c.cancel("Ongeldige zoekterm.");return;}
            c.startActivity(LiveScreen.searchIntent(app.pkg,query).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_NO_ANIMATION));
        }
        signal(open?RunSignals.OPEN:RunSignals.SEARCH);
        info("Controle","Ik controleer "+app.label+".");delay(APP,calm?320:70,this::verifyFast);
    }
    // Some search activities put the query into a focused search box and
    // wait for IME_SEARCH. Only ever send it once for this exact intent.
    private boolean finishIntent(LiveScreen screen){
        if(checkedQuery||typedSearch||filledOnly||lab||run.watch||query.isEmpty()||
           !Live.maySearch(run.goal,query)||!c.stopReady()||c.mode!=LIVE||!sameWindow(screen))return false;
        AccessibilityNodeInfo field=screen.submittedField();
        if(field==null||field.getWindowId()!=screen.window||!apps[index].pkg.contentEquals(field.getPackageName()))return false;
        checkedQuery=true;
        if(!PhoneUI.searchKey(field,query)){signal(RunSignals.REFUSED_IME);return false;}
        signal(RunSignals.IME);
        ownClick=now();changing=true;
        info("Zoeken","Ik controleer de zoekresultaten.");
        return true;
    }
    private void verifyFast(){
        if(fast==null||!fastIssued)return;
        if(c.window(true,fast.app.pkg,true)==null){
            if(++fastChecks<19){delay(APP,Live.wakeDelay(fastChecks),this::verifyFast);return;}
            finish("Ik kon de gekozen app niet vooraan vinden.",false);return;
        }
        if(query.isEmpty()){checkedFact="App staat vooraan";finish(fast.app.label+" staat vooraan.",true);return;}
        inspect((screen,unused)->{
            if(screen==null||!sameWindow(screen)){
                if(++fastChecks<19){delay(APP,Live.wakeDelay(fastChecks),this::verifyFast);return;}
                finish("De app wisselde van scherm. Ik kan de zoekactie niet bevestigen.",false);return;
            }
            if(screen.evidence.state()>=LiveFast.Evidence.LABEL){
                checkedFact="Zoekterm zichtbaar op de pagina";
                finish("Gezocht naar ‘"+query+"’ in "+fast.app.label+". "+screen.evidence.describe(),true);return;
            }
            if(fastChecks>=3&&finishIntent(screen)){delay(APP,160,this::verifyFast);return;}
            if(++fastChecks<17){delay(APP,Live.wakeDelay(fastChecks),this::verifyFast);return;}
            finish("Zoekopdracht doorgegeven aan "+fast.app.label+". "+screen.evidence.describe(),false);
        });
    }
    private void waitPage(int delay){waitObservation(APP,delay,65,this::observe,null);}
    // Only re-read or validate a not-yet-dispatched step. These callbacks
    // must never directly perform an action or accept a result on an event.
    private void waitObservation(int state,int delay,int quiet,Runnable next,ObservationWake.Slot slot){
        if(!active()||paused())return;
        if(pageJob!=null)ui.removeCallbacks(pageJob);
        Live.Run owner=run;int tag=owner.tag(),tick=owner.tick;
        phase(state);
        long since=SystemClock.uptimeMillis();
        observationWake.arm(c.targetId,apps[index].pkg,since,delay,slot==null?quiet:slot.arm(since,delay,quiet));
        pageJob=new Runnable(){
            public void run(){
                if(pageJob!=this)return;
                if(!valid(owner,tag)||owner.tick!=tick){
                    if(pageJob==this){pageJob=null;observationWake.clear();}
                    return;
                }
                int remaining=slot==null?0:observationWake.settle(SystemClock.uptimeMillis());
                if(remaining>0){ui.postDelayed(this,remaining);return;}
                pageJob=null;observationWake.clear();
                phase(CORE);
                try{next.run();}catch(RuntimeException e){c.cancel("Ik kan de nieuwe pagina niet controleren.");}
            }
        };
        ui.postDelayed(pageJob,delay);
    }
    private void probe(ObservationWake.Slot slot,int state,int ms,int quiet,Runnable next){
        if(routeScope()&&privacy==null)
            waitObservation(state,ms,quiet,next,slot);
        else delay(state,ms,next);
    }
    private boolean retryOnTime(ObservationWake.Slot slot){
        int rest=slot.remaining(SystemClock.uptimeMillis());
        if(rest==0)return false;
        delay(APP,rest,this::observe);return true;
    }
    private void recoveryRead(int delay,Runnable next){
        if(routeScope()&&privacy==null)waitObservation(RECOVERY,delay,32,next,null);
        else delay(RECOVERY,delay,next);
    }
    private void observe(){observe(false);}
    private void observe(boolean redrawn){observe(redrawn,null);}
    private void observe(boolean redrawn,LiveScreen ready){
        if(!active())return;
        if(fast!=null){if(fastIssued)verifyFast();else dispatchFast();return;}
        if(run.turns()>=run.maxTurns){report="limiet";finish("Ik bereik het doel nog niet binnen de staplimiet.",false);return;}
        if(arriving){
            if(c.window(true,apps[index].pkg,true)==null){
                if(++attempt<24){delay(APP,Live.wakeDelay(attempt),this::observe);return;}
                report="venster";c.cancel("Ik zie de gekozen app niet meer. Live gestopt.");return;
            }
            arriving=false;changing=true;attempt=settle=0;delay(APP,calm?330:run.vision?145:80,this::observe);return;
        }
        int delay=redrawn&&(path!=null||now()-lastChange>=16)?0:Live.settleDelay(now()-lastChange,settle);
        if(delay>0){settle++;delay(APP,delay,this::observe);return;}
        if(!quiet)info("Kijken","Ik kijk naar "+apps[index].label+".");
        // A recovery probe may already have produced the complete fresh
        // observation on this very callback. Never save it for later use;
        // a settle delay above discards it and takes a new full scan.
        if(ready!=null&&routeScope()&&ready.observationRevision==observationRevision&&sameWindow(ready))observed(ready);
        else inspect((screen,unused)->observed(screen));
    }
    private void observed(LiveScreen screen){
        if(screen==null){
            if(++attempt<(changing?24:7)){delay(APP,Live.wakeDelay(attempt),this::observe);return;}
            report="venster";c.cancel("Ik zie de gekozen app niet meer. Live gestopt.");return;
        }
        if(!sameWindow(screen)){
            if(screen.movement!=movement&&scrollPath.pending()&&changing&&scrollReads++<4&&
               screen.window==c.targetId&&screen.pkg.equals(apps[index].pkg)&&screen.bounds.equals(c.targetBounds)){
                delay(APP,68,this::observe);return;
            }
            reread();return;
        }
        if(changing&&scrollPath.settling(SystemClock.uptimeMillis())&&scrollReads++<4){
            delay(APP,82,this::observe);return;
        }
        changing=false;attempt=settle=0;
        if(run.reading&&!readLocation(screen)){
            report="onvolledig";finish("De oorspronkelijke pagina is niet meer in beeld.",false);return;
        }
        // A navigation bar often survives while a browser replaces its
        // page. Give an explicit loading caption a short, interruptible
        // wait even if controls remain visible. Ignore playback bars.
        if(transitionChecks>0&&routeScope()&&!screen.loading()&&screen.loadingCaption()){
            signal(RunSignals.PAGE_BUSY);
            waitPage(transitionChecks--==2?135:315);return;
        }
        transitionChecks=0;
        if(run.task&&!calm&&!lab&&screen.loading()){
            if(retryOnTime(loadingSlot))return;
            if(loadSpins<4){
                if(loadSpins==0){signal(RunSignals.LOADING);info("Laden","Ik wacht op de pagina.");}
                int wait=new int[]{145,325,650,1120}[loadSpins++];
                if(routeScope()&&privacy==null)probe(loadingSlot,APP,wait,65,this::observe);
                else waitPage(wait);
                return;
            }
            if(loadSpins==4){signal(RunSignals.BUSY);loadSpins++;}
        }else if(loadSpins!=0){
            loadingSlot.clear();signal(RunSignals.LOADED);loadSpins=0;
        }
        if(!run.reading&&routeScope()&&prior==null&&!lab&&apps.length==1&&c.allApps()){
            if(menus==null)menus=new MenuMemory(c.menus(),apps[0].pkg);
            menus.observed(screen);
        }else menus=null;
        if(!run.reading&&(localFind(screen)||reflex(screen)||run.scroll==null&&localSearch(screen)))return;
        if(!hasShared&&run.task&&!query.isEmpty()&&!typedSearch&&!checkedQuery&&
                screen.submittedField()!=null){
            if(fieldWait++==0){delay(APP,120,this::observe);return;}
            if(finishIntent(screen)){delay(APP,160,this::observe);return;}
        }
        if(simpleSearch&&typedSearch&&!query.isEmpty()&&!hasShared){
            if(screen.evidence.state()>=LiveFast.Evidence.LABEL){
                checkedFact="Zoekterm zichtbaar op de pagina";
                finish("Gezocht naar ‘"+query+"’ in "+apps[index].label+". "+screen.evidence.describe(),true);
                return;
            }
            if(loading<3){delay(APP,new int[]{90,165,310}[loading++],this::observe);return;}
        }
        // Some apps publish a bare window before their first controls.
        if(!lab&&!run.vision&&!screen.loading()&&!hasShared&&screen.seenTargets.isEmpty()&&screen.evidence.state()==0&&
                (screen.options.isEmpty()||screen.options.size()==1&&"back".equals(screen.options.get(0).type))){
            if(loading<3){
                info("Laden","Ik wacht op de app.");
                delay(APP,new int[]{115,245,485}[loading++],this::observe);return;
            }
            signal(RunSignals.EMPTY);
            if(!run.watch&&approvedTask!=run&&LiveImage.available(c)){requestImage("Android geeft hier geen knoppen door.");return;}
            finish(run.watch?Live.BLANK_WATCH:Live.BLANK,false);return;
        }
        loading=0;
        if(!hasShared&&autoInspect&&c.autoImage()&&!run.vision&&!query.isEmpty()&&
                screen.seenTargets.isEmpty()&&LiveImage.available(c)){
            requestImage("Ik bekijk de resultaten om je opdracht af te maken.");return;
        }
        if(!run.vision){submit(screen,null,null);return;}
        capture(screen,null,null);
    }
    private void capture(LiveScreen screen,LiveScreen anchor,Live.Decision proposal){
        SharedObservation snapshot=new SharedObservation(screen,anchor,proposal);
        pair=snapshot;phase(IMAGE);
        LiveImage.take(c,screen.window,screen.bounds,screen.masks,snapshot::acquired,snapshot::encoded);
    }
    // Both halves of this observation belong to the same window and task
    // epoch. Validation starts only AFTER screenshot acquisition. Encoding
    // overlaps a complete new tree scan. Nothing is submitted until both
    // have succeeded and the window, masks and choices agree.
    private SharedObservation pair;
    private void discardPair(){
        if(pair!=null){clear(pair.frame);pair.frame=null;pair=null;}
    }
    private final class SharedObservation {
        final Live.Run owner=run;
        final int tag=run.tag();
        final LiveScreen first,anchor;
        final Live.Decision proposal;
        final int tick=run.tick;
        final long serial=dispatchSerial;
        boolean started,ready;
        int checkedEvents;
        LiveScreen fresh;
        Frames frame;
        int[] pixels;
        String error;
        SharedObservation(LiveScreen first,LiveScreen anchor,Live.Decision proposal){
            this.first=first;this.anchor=anchor;this.proposal=proposal;
        }
        void mismatch(){
            discardPair();
            if(proposal!=null)retry();else reread();
        }
        boolean current(){return pair==this&&valid(owner,tag);}
        void acquired(){
            if(!current()||started)return;
            started=true;
            if(!sameWindow(first)){mismatch();return;}
            validate();
        }
        void validate(){
            checkedEvents=contentEvents;
            inspect(proposal!=null,(s,unused)->{
                if(!current())return;
                if(s==null||!sameWindow(s)||!s.key().equals(first.key())||!s.masks.equals(first.masks)){
                    mismatch();return;
                }
                fresh=s;
                if(!ready)phase(IMAGE);
                else join();
            });
        }
        void encoded(Frames image,int[] sample,String problem){
            if(!current()){clear(image);return;}
            ready=true;frame=image;pixels=sample;error=problem;
            if(!started){
                if(error!=null){join();return;}
                acquired();return;
            }
            if(fresh!=null){
                // If Android signalled more changes after an early validation
                // finished, take one final scan on the encoded side of the join.
                if(checkedEvents!=contentEvents){fresh=null;validate();return;}
                join();
            }
        }
        void join(){
            if(!current())return;
            pair=null;phase(CORE);
            if(error!=null){
                clear(frame);
                if(proposal!=null){signal(RunSignals.STALE);discardDecision();}
                if(owner.task&&imageRetries<2&&(error.equals("Eén beeld wordt nog verwerkt.")||
                   error.equals("Android verwerkt het vensterbeeld nog.")||error.startsWith("Het vensterbeeld duurde te lang."))){
                    signal(RunSignals.IMAGE_BUSY);
                    info("Beeld","Ik vraag een nieuw vensterbeeld op.");
                    delay(RECOVERY,imageRetries++==0?375:775,LiveAgent.this::observe);return;
                }
                signal(RunSignals.RETRY_IMAGE);report="controle";c.cancel(error);return;
            }
            imageRetries=0;
            if(frame==null||fresh==null||!sameWindow(first)||!sameWindow(fresh)){
                clear(frame);mismatch();return;
            }
            fresh.pairText(first,frame);
            if(proposal!=null){
                // Validate the same *unissued* model choice once. A changed
                // image goes to the planner with this already verified pair.
                if(owner.tick!=tick||serial!=dispatchSerial){clear(frame);return;}
                if(!visualScope()||!sameWindow(anchor)){
                    clear(frame);retry();return;
                }
                byte[] actual=proof(frame);
                if(actual==null){clear(frame);retry();return;}
                int found=anchor.insertedControl(fresh,proposal);
                if(found>0&&fresh.aligned(frame)&&Arrays.equals(anchor.appearance,actual)){
                    LiveScreen.Hit h=fresh.hits.get(found-1);
                    Live.Decision remapped=new Live.Decision("choose",found,0,0,"",proposal.text);
                    remapped.browse=true;
                    if(!covered(fresh,h)&&fresh.stillContent(h,true)&&
                       remapped.allowed(owner.goal,fresh.options,false,true)){
                        clear(frame);
                        signal(RunSignals.REPOSITION);
                        // No appearance attached to fresh: a second change
                        // cannot recurse. All dispatch/STOP checks run again.
                        fresh.rebound=true;
                        executeChecked(fresh,h,remapped,false);return;
                    }
                }
                signal(RunSignals.STALE);discardDecision();
                if(cursor!=null)cursor.hide();
            }
            submit(fresh,frame,pixels);
        }
    }
    private boolean visualScope(){
        return routeScope()&&run.vision&&run.task&&!run.reading&&run.scroll==null&&
            prior==null&&!pathStep&&!hintStep&&questions==0&&apps.length==1&&
            DirectAccess.ordinary(apps[index])&&c.mode==LIVE&&c.stopReady()&&ModelLink.live();
    }
    private static byte[] proof(Frames f){
        if(f==null||f.images.size()!=1)return null;
        byte[] image=f.images.get(0);
        if(image==null||image.length==0)return null;
        try{return java.security.MessageDigest.getInstance("SHA-256").digest(image);}
        catch(java.security.NoSuchAlgorithmException e){return null;}
    }
    private static void clear(Frames f){if(f!=null)f.clear();}
    private boolean sameWindow(LiveScreen s){
        return s!=null&&s.movement==movement&&s.window==c.targetId&&c.targetBounds.equals(s.bounds)&&apps[index].pkg.equals(s.pkg)
             &&c.window(false,s.pkg,true)!=null;
    }
    // A changed capture is not a missing dispatch. Only a choice waiting
    // for execution can be rejected as stale. During a rescan keep the
    // previous action receipt and its comparison baseline, never the
    // invalidated capture, node or proposed index.
    private void retry(){refresh(true);}
    private void reread(){refresh(false);}
    private void refresh(boolean pending){
        if(!active())return;
        dropPath();
        signal(pending?RunSignals.STALE:RunSignals.REOBSERVE);
        if(pending)discardDecision();
        if(!arriving&&!changing&&c.window(true,apps[index].pkg,true)==null){
            if(now()-started<3500&&run.count()<=1&&c.window(true,null,true)==null){
                if(cursor!=null)cursor.hide();
                movement++;arriving=true;attempt=0;previous="";pixels=null;scrollPath.clear();
                delay(RECOVERY,120,this::observe);return;
            }
            report="venster";c.cancel("Live gestopt. Een ander venster is actief.");return;
        }
        if(cursor!=null)cursor.hide();
        quiet=false;changing=true;
        if(run.changedTooOften()){
            if(lab||run.watch||calm||!c.direct()||recoveries++>=2){
                pause("Het scherm verandert te snel. Kies Verder zodra het stilstaat.");return;
            }
            signal(RunSignals.SETTLE);
            info("Laden","Ik wacht even tot de pagina stilstaat.");
            delay(RECOVERY,360,()->stable(null,0));return;
        }
        info("Opnieuw","Het scherm veranderde. Ik kijk opnieuw.");recoveryRead(155,this::observe);
    }
    // Drop the outstanding action and require two identical observations.
    // Never resume a user pause and never replay the stale model index.
    private void stable(String previousKey,int round){
        if(!active()||paused())return;
        inspect((screen,unused)->{
            if(screen==null||!sameWindow(screen)){reread();return;}
            String key=screen.key();
            if(key.equals(previousKey)){
                signal(RunSignals.RELOAD);
                quiet=false;observe(false,screen);return;
            }
            if(round>=4){pause("De pagina blijft veranderen. Kies Verder zodra hij stilstaat.");return;}
            delay(RECOVERY,195,()->stable(key,round+1));
        });
    }
    private void submit(LiveScreen screen,Frames image,int[] sample){
        try{
            if(!active()||run.paused()||!sameWindow(screen)){if(active()&&!run.paused())reread();return;}
            boolean identical=screen.key().equals(previous)&&!Live.different(pixels,sample);
            // A loading response requests an observation of the changed
            // page. Give Android a short, bounded chance to produce one.
            if(identical&&loadChecks>0&&last.equals("Wacht op de app")){
                waitPage(loadChecks--==2?180:320);return;
            }
            loadChecks=0;
            if(identical&&quiet){
                idleChecks=Math.min(3,idleChecks+1);
                watchAfter((run.vision?2000:1250)+idleChecks*700L);return;
            }
            if(identical&&hasShared&&!run.watch&&!run.readPage&&!last.startsWith("Wacht")){
                if(unchanged++<4){
                    int ms=run.vision?410:new int[]{95,160,265,430}[unchanged-1];
                    if(run.task&&routeScope())waitPage(ms);
                    else delay(APP,ms,this::observe);
                    return;
                }
                signal(RunSignals.NO_EFFECT);
                last="Geen zichtbare verandering. Kies een andere ingang en controleer het resultaat.";
            }
            quiet=false;attempt=unchanged=idleChecks=incomplete=0;
            // An editable result page can expose neither a back action nor
            // controls. Keep the same task so it can request window consent.
            if(screen.options.isEmpty()&&screen.seenTargets.isEmpty()&&!run.vision&&
                    (lab||run.watch||approvedTask==run||!LiveImage.available(c))){
                signal(RunSignals.EMPTY);
                finish("Ik zie hier geen bekende knoppen. Probeer Vensterbeeld als dit scherm geen privégegevens bevat.",false);return;
            }
            Live.Run r=run;int tag=r.tag();
            if(r.reading&&r.tick==0&&readingAllowed()&&image!=null)r.selectReader(screen.oneList());
            if(!r.begin(tag,now())){finish("De staplimiet is bereikt.",false);return;}
            if(!previous.isEmpty())signal(identical?RunSignals.SAME:RunSignals.CHANGED);
            previous=screen.key();pixels=sample;
            int tick=r.tick;
            awaitingPage=false;
            boolean instant=!r.vision&&!r.watch&&!calm&&(!lab||LiveLab.quick()||LiveLab.detouring());
            JSONObject payload=screen.payload(r,apps,last,this::likelyReview).put("instant",instant);
            if(r.task)payload.put("task",true);
            if(afterShield){
                if(!pinned()||!visualScope()||!scope()||!ModelLink.canContinue(r.id)){
                    report="controle";c.cancel("De eerdere verbinding of het venster is gewijzigd.");return;
                }
                payload.put("afterShield",true);afterShield=false;
            }
            if(withoutImageButton&&tick==1)payload.put("withoutImageButton",true);
            if(webPlan!=null){
                if(!scope()||!r.vision||prior!=null){c.cancel("De browseropdracht is gewijzigd.");return;}
                JSONArray terms=new JSONArray();
                for(String term:webPlan.terms)terms.put(term);
                payload.put("browserPlan",new JSONObject().put("app",webPlan.index).put("terms",terms));
                if(index==webPlan.index&&webPlan.browser.equals(screen.pkg)&&questions==0)
                    payload.put("browserState",screen.browserState());
            }
            if(r.task&&routeScope()&&prior==null){
                // Local identity only: the Python verifier never forwards it
                // to Codex or uses it as a coordinate or action permission.
                boolean eligible=screen.lookaheadMenu()&&DirectAccess.ordinary(apps[index])
                    &&c.stopReady()&&c.mode==LIVE;
                payload.put("lookaheadWindow",eligible?Integer.valueOf(screen.window):JSONObject.NULL);
                int same=eligible?screen.namedButton():0;
                if(same!=0)payload.put("navEcho",same);
            }

            if(r.task&&!lab&&!r.watch&&ModelLink.testActive())payload.put("testShape",screen.profile());
            if(r.readPage){
                if(!readLocation(screen)||image==null){
                    report="onvolledig";finish("Ik kan dit schermdeel niet meer controleren.",false);return;
                }
                screen.readPayload(payload,scrollPath,r.coverage,identical&&last.equals("Wacht op de app"));
            }
            if(r.task&&instant&&scrollPath.advanced(screen)){
                signal(RunSignals.ADVANCED);payload.put("advancedScroll",true);
            }
            if(r.task&&screen.loading())payload.put("loading",true);
            if(r.task&&r.vision&&!calm&&prior==null&&(routeScope()||c.allApps()&&apps.length>1)){
                boolean ordinary=true;
                for(Phone.Entry entry:apps)ordinary&=DirectAccess.ordinary(entry);
                if(ordinary){
                    payload.put("fastView",true);
                    // The last model answer was terminal, so no tap was
                    // pending. Permit one fresh visual check in the same
                    // window. No stale evidence, index or image is reused.
                    if(finalReviewTick==tick-1&&apps.length==1&&questions==0&&image!=null&&
                       !r.reading&&r.scroll==null&&screen.masks.isEmpty()&&!screen.loading()&&
                       !screen.loadingCaption()&&screen.window==sharedWindow&&pinned()&&c.stopReady())
                        payload.put("terminalRefresh",true);
                    if(!r.readPage){
                        int barrier=apps.length!=1?4:r.scroll!=null||!routeScope()||questions!=0||Live.restricted(r.goal)?
                            5:screen.pageBarrier();
                        if(barrier==0)payload.put("pageLane",screen.pageLane(scrollPath,last,tick));
                        else payload.put("pageBarrier",barrier);
                    }
                    if(scope()&&draftApp>0&&questions==0&&NoteRequest.NOTES.equals(apps[draftApp].pkg)&&
                        r.goal.matches("(?iu).*\\been nieuwe notitie\\b.*"))payload.put("draftRoute",draftApp);
                }
            }
            if(!clarification.isEmpty()){payload.put("clarify",clarification);clarification="";}
            if(!lab&&!r.vision&&!r.watch&&approvedTask!=r&&LiveImage.available(c))payload.put("canInspect",true);
            if(prior!=null)payload.put("prior",new JSONObject().put("goal",prior.goal).put("answer",prior.answer));
            if(r.readPage)info("Lezen",waitingAtService?"Ik wacht op Codex.":
                !readTop?"Ik zoek het begin.":!screen.canScroll("Omlaag")?"Ik controleer het einde.":"Ik lees de pagina.");
            else info("Stap "+r.turns(),instant?"Ik controleer "+apps[index].label+".":"Codex kijkt mee in "+apps[index].label+".");
            signal(RunSignals.READ);
            sharedIndex=index;sharedWindow=screen.window;sharedBounds=new Rect(screen.bounds);
            hasShared=true;decisionSent=now();phase(DECISION);
            if(image!=null&&visualScope()&&screen.aligned(image)&&screen.stableFields(screen))
                screen.appearance=proof(image);
            ModelLink.decide(payload,image,r.id,tick,(decision,error)->{
                if(!valid(r,tag)||r.tick!=tick)return;
                phase(CORE);
                if(error!=null){signal(RunSignals.ERROR);pause(error);return;}
                if(!decision.local)modelCalls++;
                if(!r.receive(tag,r.id,tick,now())){
                    signal(RunSignals.LATE);
                    if(r.task&&lateReplies++<2){
                        previous="";pixels=null;last="Het scherm veranderde voordat ik de stap kon uitvoeren. Het antwoord was te laat.";
                        info("Opnieuw","Ik controleer een nieuw scherm.");delay(RECOVERY,100,this::observe);return;
                    }
                    pause("Ik krijg geen tijdig antwoord.");return;
                }
                lateReplies=0;
                waitingAtService=r.readPage&&"wait".equals(decision.action)&&"verbinding".equals(decision.reason);
                if(r.reading&&(!readingAllowed()||!decision.action.matches("choose|wait|ask|done"))){
                    signal(RunSignals.GUARD);signal(RunSignals.READ_ONLY);finish("De leesopdracht is onderbroken.",false);return;
                }
                if(!decision.allowed(r.goal,screen.options,r.watch,r.vision,plannedSearch(screen.pkg,decision))){signal(RunSignals.GUARD);signal(RunSignals.INVALID_STEP);pause("Ik kan deze stap niet veilig uitvoeren.");return;}
                if(!sameWindow(screen)){retry();return;}
                // Verify a terminal answer and visual guidance too. Navigating
                // actions are scanned again just before dispatch in execute().
                boolean directCheck="choose".equals(decision.action)&&r.task&&
                    (!screen.options.get(decision.index-1).manual()||covered(screen,screen.hits.get(decision.index-1))||
                      routeScope()&&screen.hits.get(decision.index-1).kind!=0&&screen.duplicates(screen.hits.get(decision.index-1))==1)&&
                    !"mark".equals(screen.options.get(decision.index-1).type);
                if(!directCheck&&!"wait".equals(decision.action)&&!"ask".equals(decision.action)&&
                        !"inspect".equals(decision.action)){
                    inspect(true,(fresh,unused)->{
                        if(fresh==null||!sameWindow(fresh)||!fresh.masks.equals(screen.masks)){retry();return;}
                        if(!screen.key().equals(fresh.key())&&!screen.stillPlayerControl(fresh,decision)||
                            "done".equals(decision.action)&&!screen.retainedText(fresh)){
                            if("done".equals(decision.action)&&!decision.local&&r.vision&&r.task&&
                               screen.masks.isEmpty()&&screen.window==fresh.window&&pinned()&&
                               !r.reading&&r.scroll==null&&apps.length==1&&questions==0&&c.stopReady())
                                finalReviewTick=tick;
                            retry();return;
                        }
                        if(decision.index>0&&!fresh.hits.get(decision.index-1).same(screen.hits.get(decision.index-1))){retry();return;}
                        respond(fresh,decision);
                    });
                }else respond(screen,decision);
            });
        }catch(JSONException|RuntimeException e){c.cancel("Ik kon de waarneming niet doorgeven.");}
        finally{clear(image);}
    }
    private void requestImage(String reason){
        if(active()&&approvedTask==run&&!run.vision){
            report="toegang";finish("Deze opdracht loopt zonder beeld. Ik kon de inhoud niet controleren.",false);return;
        }
        if(!active()||lab||run.watch||run.vision||!LiveImage.available(c)){
            finish(reason,false);return;
        }
        Live.Run owner=run;int tag=owner.tag();StringBuilder names=new StringBuilder();
        for(Phone.Entry e:apps){if(names.length()>0)names.append(", ");names.append(e.label);}
        DirectAccess access=ModelLink.approvals();
        boolean eligible=c.allApps()&&prior==null&&!calm&&access!=null;
        List<Phone.Entry> scope=Arrays.asList(apps);
        for(Phone.Entry e:apps)if(!DirectAccess.ordinary(e))eligible=false;
        confirm=true;
        Runnable proceed=()->{
            if(!confirm||!valid(owner,tag)||!LiveImage.available(c))return;
            if(c.window(false,apps[index].pkg,true)==null){c.cancel("De actieve app is veranderd.");return;}
            signal(RunSignals.VISION);
            confirm=false;owner.vision=true;previous="";pixels=null;quiet=false;loading=0;
            if(hasShared||query.isEmpty())last="Vensterbeeld is nu beschikbaar. Ga verder op dit scherm.";
            c.layout(LIVE);info("Kijken","Ik controleer de huidige pagina.");
            delay(APP,165,this::observe);
        };
        if(eligible&&(access.imagesAllowed(scope)||autoInspect&&c.autoImage())){
            proceed.run();return;
        }
        Runnable remember=eligible?()->{
            if(!confirm||!valid(owner,tag)||access!=ModelLink.approvals()||!c.allApps()||
                !LiveImage.available(c)||c.window(false,apps[index].pkg,true)==null)return;
            access.rememberImages(scope);proceed.run();
        }:null;
        signal(RunSignals.SHARE);phase(SHARE);c.helper.liveVision(reason,names.toString(),proceed,remember);
    }
    private void respond(LiveScreen screen,Live.Decision decision){
        if(run.reading&&!readLocation(screen)){
            report="onvolledig";finish("De gekozen pagina is niet meer in beeld.",false);return;
        }
        if(run.readPage){
            boolean done="done".equals(decision.action);
            boolean go="choose".equals(decision.action);
            Live.PageVerdict evidence=run.coverage.verdict(decision.pages);
            if(done&&readTop&&evidence==Live.PageVerdict.CHECK_EDGE&&screen.surfaces==1&&
                    !screen.loading()&&!screen.loadingCaption()&&!screen.canScroll("Omlaag")&&
                    screen.canScroll("Omhoog")&&run.waits()<3&&run.waitMore()){
                signal(RunSignals.UNCONFIRMED);
                last="Wacht op de app";info("Controle","Ik controleer het einde opnieuw.");
                delay(APP,210,this::observe);return;
            }
            if(!readLocation(screen)||(go||done)&&(screen.surfaces!=1||screen.loading()||screen.loadingCaption())||
                go&&!screen.options.get(decision.index-1).label.equals(readTop?"Omlaag":"Omhoog")||
                done&&(!readTop||!screen.canScroll("Omhoog")||screen.canScroll("Omlaag")||
                      !last.equals("Wacht op de app")||evidence!=Live.PageVerdict.COMPLETE)){
                report="onvolledig";signal(RunSignals.UNCONFIRMED);
                finish("De volledige pagina kon niet worden gecontroleerd.",false);return;
            }
            if(done)checkedFact=decision.pages+" schermdelen gelezen";
        }
        if(run.scroll!=null&&"done".equals(decision.action)&&!run.vision&&
           !run.scroll.visible(screen.options,screen.seenTargets)){
            signal(RunSignals.UNCONFIRMED);retry();return;
        }
        progress=decision.total>1?decision.reached+"/"+decision.total+" doelen  ·  ":"";
        if("watch".equals(decision.action)||"point".equals(decision.action)||
            run.watch&&"choose".equals(decision.action))guidance=decision.text;
        if(lab&&("point".equals(decision.action)||"watch".equals(decision.action))){
            finish("De proef vraagt om een knopkeuze. Ik stop hier.",false);return;
        }
        switch(decision.action){
            case "inspect":requestImage(decision.text);return;
            case "ask":
                if(run.task&&"keuze".equals(decision.reason)&&questions<3&&!Live.privateText(decision.text)){
                    question=decision.text;questions++;confirm=true;
                    if(cursor!=null)cursor.hide();
                    signal(RunSignals.QUESTION);phase(ANSWER);c.helper.liveQuestion(question);return;
                }
                switch(decision.reason){
                    case "keuze":case "toegang":case "veiligheid":case "verbinding":report=decision.reason;break;
                    default:report=run.task?"vastgelopen":"overname";
                }
                finish(decision.text,false);return;
            case "done":
                if(run.watch){follow(decision.text);return;}
                if(lab&&(!LiveLab.solved()||run.count()!=LiveLab.actions())){finish("De oefening is nog niet klaar.",false);return;}
                signal(RunSignals.ARRIVED);
                if(!query.isEmpty()&&!run.vision&&screen.evidence.state()<LiveFast.Evidence.LABEL){
                    signal(RunSignals.UNCONFIRMED);
                    if(run.task&&fieldWait++<3){
                        info("Controle","Ik wacht op de zoekresultaten.");
                        last="Wacht op de app";delay(APP,260,this::observe);return;
                    }
                    report="onvolledig";
                    finish("Ik kon geen zoekresultaat op de pagina bevestigen.",false);return;
                }
                interpreted=run.readPage||!decision.local;
                if(!run.readPage&&!screen.seenTargets.isEmpty()){
                    StringBuilder found=new StringBuilder();
                    for(String name:screen.seenTargets){
                        if(found.length()+name.length()>64)break;
                        if(found.length()>0)found.append(" en ");
                        found.append('‘').append(name).append('’');
                    }
                    if(found.length()>0)checkedFact=found+" zichtbaar";
                }
                if(checkedFact.isEmpty()&&screen.evidence.state()>=LiveFast.Evidence.LABEL)
                    checkedFact="Zoekterm zichtbaar op de pagina";
                if(checkedFact.isEmpty())checkedFact="App staat vooraan";
                finish(decision.text,true);return;
            case "wait":
                if(!run.waitMore()){signal(RunSignals.WAIT_END);report="vastgelopen";finish("De app geeft nog geen controleerbaar resultaat.",false);return;}
                boolean recovery=decision.reason.matches("herstel|route|controle|verbinding");
                loadChecks=run.task&&(!run.vision||routeScope())&&!recovery&&"laden".equals(decision.reason)&&run.waits()<=2?2:0;
                last="Wacht op de app";info(recovery?"Herstel":"Wachten",decision.text);
                if(run.readPage)delay(APP,run.waits()==1?210:390,this::observe);
                else if(recovery)delay(RECOVERY,100,this::observe);
                else if(run.task&&!lab&&!calm&&lastChange>decisionSent&&"laden".equals(decision.reason)&&
                        run.waits()<=2&&!screen.loading()){
                    signal(RunSignals.AWAKE);waitPage(30);
                }else if(run.task&&!lab&&!calm&&"laden".equals(decision.reason))
                    waitPage(new int[]{245,420,780,1290,1950,2800}[run.waits()-1]);
                else delay(APP,run.task?new int[]{245,420,780,1290,1950,2800}[run.waits()-1]:550,this::observe);
                return;
            case "watch":follow(decision.text);return;
            case "point":
                int x=screen.bounds.left+(int)(screen.bounds.width()*decision.x/1000f);
                int y=screen.bounds.top+(int)(screen.bounds.height()*decision.y/1000f);
                if(!screen.bounds.contains(x,y)){finish(decision.text,false);return;}
                cursor.aim(new Rect(x-c.dp(17),y-c.dp(17),x+c.dp(17),y+c.dp(17)));
                mark(decision.text);return;
            case "choose":break;
            default:c.cancel("Geen bruikbare stap.");return;
        }
        LiveScreen.Hit selected=screen.hits.get(decision.index-1);
        if(lab&&(!selected.option.type.equals("nav")||!LiveLab.accepts(selected.option.label))){
            finish("De voorgestelde stap past niet bij het oefenscherm.",false);return;
        }
        if(selected.box!=null&&!"scroll".equals(selected.option.type))cursor.aim(selected.box,quickButton(screen,selected,decision));
        if(selected.option.type.equals("mark")||run.watch&&selected.option.type.equals("named")){mark(decision.text);return;}
        String note=actionText(selected,decision.value);
        info("Straks",note);
        boolean ordinary=c.allApps()&&!lab&&!run.watch&&!calm&&prior==null;
        for(Phone.Entry entry:apps)if(!DirectAccess.ordinary(entry))ordinary=false;
        boolean browse=(decision.browse||ordinary||routeScope())&&run.vision&&!run.watch&&!calm&&!lab&&c.direct()&&
            screen.canBrowse(selected,routeScope());
        decision.browse=browse;
        boolean returnFromContent=ordinary&&"back".equals(selected.option.type)&&openedRow!=null&&
            screen.hits.stream().noneMatch(h->h.option.label.equals(openedRow));
        boolean granted=selected.option.manual()&&covered(screen,selected);
        boolean manual=screen.duplicates(selected)>1||selected.option.manual()&&!granted&&!browse&&!returnFromContent&&
            !((directNav||ordinary&&run.vision)&&!run.watch&&DirectAccess.navigation(run.goal,selected.option));
        if(decision.verified){
            if(!routeScope()){c.cancel("Directe bediening staat uit.");return;}
            if(manual||browse||!run.task||prior!=null||!screen.lookaheadMenu()||!c.stopReady()){retry();return;}
        }
        if(manual){
            int why=screen.duplicates(selected)>1?RunSignals.REVIEW_DUPLICATE:
                "Pictogram".equals(selected.option.label)?RunSignals.REVIEW_ICON:
                routeScope()?RunSignals.REVIEW_ACTION:RunSignals.REVIEW_SCOPE;
            signal(why);
            String reason=why==RunSignals.REVIEW_DUPLICATE?"Er zijn meerdere knoppen met dezelfde naam.":
                why==RunSignals.REVIEW_ICON?"De app geeft deze knop geen naam.":
                why==RunSignals.REVIEW_SCOPE?"Deze stap valt buiten je startkeuze.":
                "Ik kan niet vaststellen of deze knop alleen een pagina opent.";
            delay(PREVIEW,calm?720:350,()->{
                if(!sameWindow(screen)){retry();return;}
                confirm=true;
                Live.Run approval=run;int tag=run.tag();
                signal(RunSignals.REVIEW);phase(RunTiming.REVIEW);c.helper.liveReview(note,reason,()->{
                    if(!confirm||!valid(approval,tag))return;
                    signal(RunSignals.ACCEPT);
                    confirm=false;c.layout(LIVE);if(!active())return;
                    info("Controle",note);delay(PREVIEW,calm?470:135,()->execute(screen,selected,decision));
                });
            });
        }else {
            boolean fastNav=lab?LiveLab.longTest()&&decision.local:c.direct()&&(granted||directNav||decision.local||browse||run.vision&&"nav".equals(selected.option.type));
            boolean readScroll=run.vision&&run.task&&routeScope()&&"scroll".equals(selected.option.type);
            int preview=calm?680:readScroll||quickButton(screen,selected,decision)?18:"input".equals(selected.option.type)?50:
                    fastNav?(browse?(routeScope()?28:95):run.vision&&routeScope()&&"nav".equals(selected.option.type)&&
                       !Live.player(selected.option.label)?28:60):selected.box==null?115:165;
            delay(PREVIEW,preview,()->execute(screen,selected,decision,granted));
        }
    }
    private String actionText(LiveScreen.Hit h,String q){
        switch(h.option.type){
            case "app":return "Open "+h.option.label;
            case "search":return "Zoek ‘"+q+"’ in "+apps[index].label;
            case "input":return "Vul ‘"+q+"’ in het lege zoekveld in";
            case "write":return "Tekst invoegen in "+apps[index].label+"\n\n"+q;
            case "back":return "Eén scherm terug";
            case "scroll":return "Scroll "+h.option.label.toLowerCase(Locale.ROOT);
            default:return "Tik op ‘"+h.option.label+"’";
        }
    }
    private void mark(String message){
        if(run.watch){follow(message);return;}
        info("Hier",message);delay(PREVIEW,3200,()->finish(message,true));
    }
    private void follow(String message){
        quiet=true;last="Ik wachtte tot de gebruiker het scherm veranderde.";
        info("Meekijken",message);
        if(spoken)c.helper.liveRead(message);
        watchAfter(1650);
    }
    private void watchAfter(long delay){
        if(!active()||!run.watch||run.paused())return;
        phase(WATCH);
        if(watchJob!=null){
            if(watchDue<=now()+delay)return;
            ui.removeCallbacks(watchJob);
        }
        watchDue=now()+delay;Live.Run owner=run;int tag=owner.tag();
        watchJob=()->{
            watchJob=null;
            if(!valid(owner,tag))return;
            try{cursor.hide();observe();}catch(RuntimeException e){c.cancel("Meekijken is gestopt.");}
        };
        ui.postDelayed(watchJob,delay);
    }
    private void execute(LiveScreen before,LiveScreen.Hit expected,Live.Decision d){
        execute(before,expected,d,false);
    }
    private void execute(LiveScreen before,LiveScreen.Hit expected,Live.Decision d,boolean granted){
        if(!"scroll".equals(expected.option.type)&&!c.clearTarget(expected.box,true)){
            delay(PREVIEW,200,()->executeChecked(before,expected,d,granted));return;
        }
        executeChecked(before,expected,d,granted);
    }
    // Only a unique structural navigation step resolved locally.
    // Reviews, choices, app switches, text, player controls and watch mode
    // retain their normal timing. Both full scans stay in place.
    private boolean quickButton(LiveScreen s,LiveScreen.Hit h,Live.Decision d){
        return d.local&&run.task&&!calm&&(!run.vision||routeScope())&&!run.watch&&prior==null&&
            (lab?LiveLab.longTest():c.direct())&&h.box!=null&&"nav".equals(h.option.type)&&
            !Live.player(h.option.label)&&s.duplicates(h)==1;
    }
    private void waitForRedraw(long since){
        Live.Run owner=run;int tag=owner.tag();
        boolean compiled=path!=null&&routeScope();
        phase(APP);
        if(compiled){
            receiptClock.arm(c.targetId,apps[index].pkg,since,(early,scrolled)->{
                if(!valid(owner,tag))return;
                phase(CORE);
                if(early)signal(RunSignals.REDRAW);
                try{observe(!scrolled);}catch(RuntimeException e){c.cancel("Ik kan het volgende scherm niet controleren.");}
            });
            return;
        }
        int fallback=70;
        redrawSince=since;redrawEvents=0;redrawDue=now()+fallback;
        redraw=new Runnable(){
            public void run(){
                if(redraw!=this)return;
                redraw=null;
                if(!valid(owner,tag))return;
                phase(CORE);
                if(redrawEvents>0)signal(RunSignals.REDRAW);
                try{observe(redrawEvents==1);}catch(RuntimeException e){c.cancel("Ik kan het volgende scherm niet controleren.");}
            }
        };
        ui.postDelayed(redraw,fallback);
    }
    private void executeChecked(LiveScreen before,LiveScreen.Hit expected,Live.Decision d,boolean granted){
        executeChecked(before,expected,d,granted,before,0);
    }
    private void executeChecked(LiveScreen before,LiveScreen.Hit expected,Live.Decision d,
                                boolean granted,LiveScreen anchor,int redraws){
        if(!sameWindow(before)){retry();return;}
        // Retain only an unissued structural choice. No visual/model proof,
        // consented review, text, click receipt or scrolling is reusable.
        boolean exactNav=routeScope()&&!run.vision&&!granted&&!d.verified&&!d.browse&&prior==null&&
            !run.reading&&before.plainPage()&&!before.loadingCaption()&&!Live.player(expected.option.label)&&
            before.stableButtonIndex(before,d,run.goal)==d.index;
        boolean compiled=pathStep&&path!=null&&routeScope()&&!hintStep&&quickButton(before,expected,d);
        final Live.Run owner=run;final int tag=owner.tag(),tick=owner.tick;final long serial=dispatchSerial;
        Runnable validateAgain=compiled||exactNav?()->{
            if(!valid(owner,tag)||owner.tick!=tick||dispatchSerial!=serial)return;
            if(!routeScope()||!sameWindow(anchor)){retry();return;}
            executeChecked(before,expected,d,granted,anchor,redraws);
        }:null;
        inspect(true,validateAgain,(after,notUsed)->{
            if(after==null||!sameWindow(after)||!after.masks.equals(before.masks)||
               before.rebound&&(!visualScope()||!before.stableFields(after)||!before.retainedText(after))){
                retry();return;
            }
            if(d.verified){
                if(!routeScope()){c.cancel("Directe bediening staat uit.");return;}
                if(!before.sameLookaheadMenu(after,d)||!c.stopReady()||c.mode!=LIVE){retry();return;}
            }
            int resolved=d.index;
            boolean shifted=!after.key().equals(before.key());
            if(shifted&&redraws==0&&pathStep&&path!=null&&routeScope()&&!hintStep&&
                d.local&&d.browse&&prior==null&&!granted&&run.vision&&c.stopReady()&&c.mode==LIVE){
                int moved=path.relocate(before,after,d.index);
                if(moved>0){
                    Live.Decision again=new Live.Decision("choose",moved,0,0,"","Ik controleer de verplaatste titel.",true);
                    if(again.allowed(run.goal,after.options,false,true)){
                        signal(RunSignals.REPOSITION);
                        respond(after,again);return;
                    }
                }
                retry();return;
            }
            if(redraws>0||shifted&&pathStep&&path!=null&&routeScope()&&!hintStep){
                if(!pathStep||path==null||!routeScope()||hintStep||prior!=null||granted||
                    !quickButton(before,expected,d)||!anchor.layoutOnly(after,d)){retry();return;}
                if(shifted){
                    if(redraws>=2){retry();return;}
                    LiveScreen.Hit next=after.hits.get(d.index-1);
                    if(!next.sameTarget(expected)||!c.clearTarget(next.box,false)||!c.stopReady()){retry();return;}
                    signal(RunSignals.REPOSITION);
                    cursor.aim(next.box,true);
                    // Re-observe the entire window. Require two identical
                    // observations within 8 px of the original, no drift.
                    delay(PREVIEW,redraws==0?22:47,()->executeChecked(after,next,d,false,anchor,redraws+1));
                    return;
                }
            }else if(shifted){
                if(!granted&&d.browse&&visualScope()&&before.insertedControl(after,d)>0){
                    capture(after,before,d);return;
                }
                if(run.task)resolved=before.stableButtonIndex(after,d,run.goal);
                else if(!before.stillPlayerControl(after,d))resolved=-1;
            }
            if(resolved<1||resolved>after.hits.size()){retry();return;}
            LiveScreen.Hit h=after.hits.get(resolved-1);
            Live.Decision checked=resolved==d.index?d:
                new Live.Decision("choose",resolved,0,0,"",d.text,d.local);
            if(!h.same(expected)||!after.fresh(h)||!checked.allowed(run.goal,after.options,run.watch,run.vision,plannedSearch(after.pkg,checked))){
                retry();return;
            }
            if(pathStep&&(!routeScope()||path==null||!after.plainPage()||
                (hintStep?menus==null||!c.allApps()||!menus.validHint(after,resolved):path.next(after)!=resolved))){
                retry();return;
            }
            if(granted&&(!covered(after,h)||h.resultButton&&
               !PhoneUI.resultButton(h.control,h.origin,h.option.label))){retry();return;}
            if("write".equals(h.option.type)&&d.value.indexOf('\n')>=0&&!h.multiline){
                signal(RunSignals.REJECT);
                if(run.task&&blockedMoves++<2){
                    last="Dit tekstvak heeft één regel. Gebruik één regel met dezelfde inhoud.";
                    delay(RECOVERY,100,this::observe);return;
                }
                report="onvolledig";finish("Dit veld heeft maar één regel. Er is niets ingevuld.",false);return;
            }
            if(d.browse&&(!c.direct()||!run.vision||run.watch||calm||!after.stillContent(h,routeScope()))){retry();return;}
            if(pathStep&&d.browse&&d.local&&run.count()==0&&!calm){
                int remaining=after.resultPreview(h,0,now()-started);
                if(remaining>0){
                    // Preserve the usual early drift/relocation check.
                    // A fresh third observation must still match the
                    // newly confirmed control when the renderer is ready.
                    delay(PREVIEW,remaining,()->executeChecked(after,h,d,granted,anchor,redraws));
                    return;
                }
            }
            if(!"scroll".equals(h.option.type)&&!c.clearTarget(h.box,false)){
                signal(RunSignals.PROTECTED);
                finish("De knop ligt onder STOP. Verplaats de balk en probeer opnieuw.",false);return;
            }
            if(!c.stopReady()||c.mode!=LIVE||!ModelLink.live()){c.cancel("Bediening gestopt.");return;}
            if(run.reading&&(!readLocation(after)||after.surfaces!=1||
                !"scroll".equals(h.option.type)||run.readPage&&!h.option.label.equals(readTop?"Omlaag":"Omhoog"))){
                report="onvolledig";finish("De lijst is veranderd tijdens het lezen.",false);return;
            }
            // A grouped read is the only locally scheduled visual scroll
            // outside explicit reading and target search. Recheck the lane
            // after the preview, including on a dynamic list or toolbar.
            boolean readingGroup=d.local&&run.task&&run.vision&&!run.readPage&&run.scroll==null&&
                "scroll".equals(h.option.type);
            if(readingGroup&&(!routeScope()||prior!=null||apps.length!=1||questions!=0||
               !"Omlaag".equals(h.option.label)||after.pageBarrier()!=0||
               after.pageLane(scrollPath,last,run.tick)!=2)){retry();return;}
            boolean advanced=scrollPath.advanced(h,after.pkg,after.window);
            if("scroll".equals(h.option.type)&&run.vision&&run.task){
                if(advanced)signal(RunSignals.ADVANCED);
                else if(last.startsWith("Scroll "))signal(RunSignals.MOTION_UNKNOWN);
            }
            if(run.scroll!=null&&run.scroll.visible(after.options,after.seenTargets)&&
               !(seeking&&after.page!=null&&after.page.clipped(after))){
                // It appeared during the preview. Drop the gesture; obtain
                // a new observation before accepting any terminal answer.
                retry();return;
            }
            boolean find=seeking&&d.local&&"scroll".equals(h.option.type);
            if(find&&(!seekScope()||after.page==null||after.page.direction(after)!=resolved||
               findCount>0&&!lastJump&&!advanced&&!(findCount==1&&scrollPath.initialIndex(h,after.pkg,after.window)))){
                seeking=false;retry();return;
            }
            AccessibilityNodeInfo jump=find&&!jumpUsed?after.page.jump(before.page,h):null;
            if(!c.stopReady()||c.mode!=LIVE||!ModelLink.live()){c.cancel("Bediening gestopt.");return;}
            if(!run.reserve(run.tag(),now(),after.visualKey(pixels)+(jump!=null?"#show":""),h.option,advanced)){
                dropPath();scrollPath.clear();
                signal(RunSignals.REPEAT);
                if(run.task&&blockedMoves++<3&&run.turns()<run.maxTurns&&run.count()<run.maxActions){
                    previous="";last="De navigatiestap lukte niet. Herhaling tegengehouden. Kies een andere ingang.";
                    cursor.hide();info("Andere route","Ik controleer een andere ingang.");
                    delay(RECOVERY,100,this::observe);return;
                }
                report=run.count()>=run.maxActions?"limiet":"vastgelopen";
                finish("Ik dreig dezelfde stap te herhalen. Controleer het scherm.",false);return;
            }
            ++dispatchSerial;
            if(lab&&!LiveLab.accepts(h.option.label)){c.cancel("Oefening gestopt.");return;}
            cursor.hide();last=actionText(h,d.value);if(last.length()>145)last=last.substring(0,142)+"…";
            long dispatched=SystemClock.uptimeMillis();
            if(!"scroll".equals(h.option.type))scrollPath.clear();
            ownClick=now();changing=true;
            if(h.option.type.equals("app")){switchApp(h.app);return;}
            if("write".equals(h.option.type)){
                if(!TextCommand.proposal(run.goal,d.value)||!h.option.manual()||!after.fresh(h)||!c.stopReady()){
                    c.cancel("Het tekstvak is veranderd.");return;
                }
                Bundle args=new Bundle();args.putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE,d.value);
                boolean accepted=h.control.performAction(h.action,args);
                signal(accepted?RunSignals.TYPE:RunSignals.REJECT);
                // Some editors publish the new value after returning from
                // SET_TEXT. Never submit twice, including after a false return.
                delay(APP,55,()->verifyWrite(after,h,d.value,0,false));
                return;
            }
            boolean success=false;
            switch(h.option.type){
                case "nav":case "review":case "named":case "compose":
                    success=h.control.performAction(h.action);break;
                case "scroll":
                    if(jump!=null){
                        jumpUsed=true;signal(RunSignals.FIND_SHOW);
                        success=PageSeek.show(jump);
                    }else{
                        int move=PageSeek.action(h,find||run.reading||readingGroup);
                        success=move!=0&&h.control.performAction(move);
                    }
                    if(find){
                        seeking=false;lastJump=jump!=null;
                        if(success){findCount++;findOrigin=h;}
                        else if(jump==null)findAbandoned=true;
                    }
                    break;
                case "input":
                    if(!LiveScreen.emptySearch(h.control)||!Live.maySearch(run.goal,d.value))break;
                    Bundle b=new Bundle();b.putCharSequence(AccessibilityNodeInfo.ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE,d.value);
                    success=h.control.performAction(h.action,b);break;
                case "search":
                    if(!Live.maySearch(run.goal,d.value)&&!plannedSearch(after.pkg,d))break;
                    Intent i;
                    if(BrowserSearch.DIRECT.equals(h.option.label)){
                        if(!directWeb(after)||!plannedSearch(after.pkg,d))break;
                        i=new Intent(Intent.ACTION_VIEW,android.net.Uri.parse(
                            BrowserSearch.ENDPOINT+android.net.Uri.encode(d.value))).setPackage(after.pkg)
                            .putExtra("com.android.browser.application_id",c.getPackageName());
                    }else i=LiveScreen.searchIntent(after.pkg,d.value);
                    ResolveInfo r=c.getPackageManager().resolveActivity(i,PackageManager.MATCH_DEFAULT_ONLY);
                    if(r==null||r.activityInfo==null||!r.activityInfo.exported||!after.pkg.equals(r.activityInfo.packageName))break;
                    c.startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_NO_ANIMATION));success=true;break;
                case "back":success=c.performGlobalAction(AccessibilityService.GLOBAL_ACTION_BACK);break;
            }
            if(!success){
                dropPath();
                scrollPath.clear();
                signal(RunSignals.REJECT);
                if(!lab&&("nav".equals(h.option.type)||"scroll".equals(h.option.type)||"search".equals(h.option.type)||
                    "input".equals(h.option.type)||"review".equals(h.option.type)||"named".equals(h.option.type))&&run.failedNavigation()){
                    previous="";last="De navigatiestap lukte niet. Kies een andere ingang.";
                    info("Andere route","Ik kijk waar ik verder kan.");attempt=0;
                    delay(RECOVERY,calm?475:150,this::observe);return;
                }
                report="vastgelopen";finish("Android accepteert deze stap niet. Ik kon het doel nog niet bereiken.",false);return;
            }
            awaitingPage=!d.local&&hasShared&&("nav".equals(h.option.type)||"review".equals(h.option.type)||
                "named".equals(h.option.type)||"search".equals(h.option.type)||"scroll".equals(h.option.type)||
                "back".equals(h.option.type));
            incomplete=0;
            if(redraws>0)signal(RunSignals.REPOSITION_OK);
            if(menus!=null)menus.accepted(after,h);
            if(pathStep&&path!=null){
                if(hintStep)path.visitedMenu(after);
                else path.committed(after);
                hintStep=pathStep=false;
            }
            if("compose".equals(h.option.type))createdNote=true;
            if(run.task&&"scroll".equals(h.option.type)){
                if(run.readPage)run.coverage.moved(h.option.label);
                scrollReads=0;scrollPath.arm(h,after.pkg,after.window,dispatched);
            }
            signal("input".equals(h.option.type)?RunSignals.FIELD:"search".equals(h.option.type)?RunSignals.SEARCH:
                "scroll".equals(h.option.type)?RunSignals.SCROLL:"back".equals(h.option.type)?RunSignals.BACK:RunSignals.TOUCH);
            run.progressed(now());blockedMoves=recoveries=0;
            openedRow=d.browse?h.option.label:null;
            if(d.browse&&h.kind==PhoneUI.PAGE)signal(RunSignals.TASK_ROW);
            if("input".equals(h.option.type)||"search".equals(h.option.type)){
                query=d.value;filledOnly="input".equals(h.option.type);
            }else if(!"scroll".equals(h.option.type)){query="";filledOnly=false;}
            info("Controle","Ik controleer het resultaat.");attempt=0;
            boolean page=routeScope()&&run.task&&prior==null&&(
                d.browse||"nav".equals(h.option.type)&&!ReflexPath.label(h.option.label).isEmpty());
            if(find||run.vision&&run.task&&routeScope()&&"scroll".equals(h.option.type)){
                if(run.task&&routeScope())transitionChecks=2;
                waitForPage(dispatched);return;
            }
            if(page&&path==null||"search".equals(h.option.type))transitionChecks=2;
            if(quickButton(after,h,d)||page){waitForRedraw(dispatched);return;}
            if(filledOnly&&"input".equals(h.option.type)&&!lab&&!run.watch){
                delay(APP,calm?475:55,()->submitSearch(after,h,d.value,0,false));return;
            }
            int firstCheck="scroll".equals(h.option.type)?165:"search".equals(h.option.type)?125:70;
            delay(APP,calm?475:Math.max(run.vision?125:60,firstCheck),this::observe);
        });
    }
    private static final int[] WRITE_BACKOFF={95,155,250,375,500,550};
    private void verifyWrite(LiveScreen before,LiveScreen.Hit hit,String expected,int attempt,boolean matched){
        // Read only the original node in the original window. A replacement
        // with the same caption, a changed field or a hint is not proof.
        AccessibilityNodeInfo n=hit.control;
        if(sameWindow(before)&&n.refresh()&&n.getWindowId()==before.window&&
           n.getPackageName()!=null&&before.pkg.contentEquals(n.getPackageName())&&
           EditorTarget.accepts(n)&&hit.field.equals(EditorTarget.hints(n))){
            CharSequence actual=n.isShowingHintText()?null:n.getText();
            if(actual!=null&&expected.contentEquals(actual)){
                if(!matched){
                    delay(APP,60,()->verifyWrite(before,hit,expected,attempt,true));return;
                }
                checkedFact="Ingevoerde tekst exact teruggelezen";
                finish("Tekst ingevoegd. Niets verzonden.",true);return;
            }
            if(!matched&&(actual==null||actual.length()==0)&&attempt<WRITE_BACKOFF.length){
                if(attempt==0)signal(RunSignals.WRITE_DELAY);
                delay(APP,WRITE_BACKOFF[attempt],()->verifyWrite(before,hit,expected,attempt+1,false));return;
            }
        }
        signal(RunSignals.WRITE_FAIL);
        report="onvolledig";
        finish("Ik kon de ingevoerde tekst niet bevestigen. Ik heb niets opnieuw ingevoerd of verzonden.",false);
    }
    private String openedRow;
    private static final int[] SEARCH_BACKOFF={90,155,270,425};
    private void submitSearch(LiveScreen before,LiveScreen.Hit hit,String text,int attempt,boolean seen){
        if(!c.stopReady()||!ModelLink.live()||c.mode!=LIVE){c.cancel(null);return;}
        AccessibilityNodeInfo n=hit.control;
        if(filledOnly&&text.equals(query)&&c.targetId==before.window&&movement==before.movement&&
           n.getWindowId()==before.window&&c.window(false,before.pkg,true)!=null&&
           Live.maySearch(run.goal,text)){
            try{
                int key=PhoneUI.searchAction(n,text);
                if(n.getWindowId()!=before.window||n.getPackageName()==null||!before.pkg.contentEquals(n.getPackageName()))key=-1;
                boolean pending=key==PhoneUI.TEXT_PENDING&&!seen;
                // Many apps search automatically and never offer an IME
                // action. Reserve the longest wait for a late field value.
                if((key==0&&(!seen||attempt<3)||pending)&&attempt<SEARCH_BACKOFF.length){
                    signal(pending?RunSignals.FIELD_DELAY:RunSignals.IME_DELAY);
                    // The field and search action may arrive in either order.
                    // Once the text has matched, any subsequent clearing is
                    // an edit. Never retry a key that has already been sent.
                    delay(APP,SEARCH_BACKOFF[attempt],()->submitSearch(before,hit,text,attempt+1,!pending));return;
                }
                if(key>0&&n.getWindowId()==before.window&&before.pkg.contentEquals(n.getPackageName())&&
                   c.stopReady()&&n.performAction(key)){
                    signal(RunSignals.IME);
                    filledOnly=false;checkedQuery=true;ownClick=now();changing=true;
                    info("Zoeken","Ik controleer de zoekresultaten.");
                }else signal(RunSignals.REFUSED_IME);
            }catch(RuntimeException ignored){signal(RunSignals.REFUSED_IME);}
        }
        delay(APP,145,this::observe);
    }
    private void switchApp(int next){
        openedRow=null;
        if(lab||run.watch||next<0||next>=apps.length||!c.stopReady()||Live.blocked(apps[next].pkg,apps[next].label)){
            c.cancel("Onbekende bestemming.");return;
        }
        query="";filledOnly=false;arriving=changing=true;attempt=0;index=next;
        if(!PhoneApps.start(c,apps[next])){signal(RunSignals.REJECT);c.cancel("De gekozen app is niet beschikbaar.");return;}
        run.progressed(now());blockedMoves=recoveries=0;
        signal(RunSignals.OPEN);transitionChecks=2;
        info("Openen",apps[next].label);last="App geopend via het gekozen starticoon.";
        delay(APP,calm?540:70,this::observe);
    }
    void primary(){
        if(!active()||now()<arm)return;
        if(paused())resume();else pause("Gepauzeerd. Er gaat nu niets naar Codex.");
    }
    void secondary(){
        if(!active()||now()<arm)return;
        if(paused())edit();else details();
    }
    void details(){
        if(!active()||now()<arm)return;
        if(!paused())pause(summary);
        if(!paused())return;
        Live.Run r=run;int t=r.tag();
        c.helper.liveDetails(r.goal,summary,
            ()->{if(run==r&&r.tag()==t&&paused())resume();},
            ()->{if(run==r&&r.tag()==t&&paused())edit();});
    }
    void pause(String why){pause(why,false);}
    private void pause(String why,boolean retain){
        if(!active()||run.paused())return;
        Rect bounds=sharedBounds;
        question=clarification="";
        dropPath();signal(RunSignals.HOLD);phase(PAUSE);run.pause();summary=why;events(false);clearWork();
        retainedPause=retain;awaitingPage=afterShield=false;
        if(retain){
            sharedBounds=bounds;
            menus=null;previous=last=query=guidance="";
            openedRow=null;checkedQuery=filledOnly=typedSearch=false;
        }else{
            if(hasShared)ModelLink.stop("pauze",run.count());
            hasShared=false;
        }
        confirm=false;quiet=false;pixels=null;
        if(cursor!=null)cursor.hide();c.helper.liveQuiet();
        c.layout(LIVE_PAUSE);if(!active())return;
        c.liveStatus("PAUZE  ·  "+why);arm=now()+330;
        Live.Run r=run;
        int tag=r.tag();
        ui.postDelayed(()->{if(run==r&&r.tag()==tag&&r.paused())expire();},Math.max(1,(retain?heldUntil:r.end)-now()));
    }
    private void resume(){
        boolean restore=retainedPause;
        if(restore){
            if(!active()||now()>=heldUntil||!scope()||!c.stopReady()||!ModelLink.canContinue(run.id)||
               !run.resumeObservation(now())){expire();return;}
            retainedPause=false;afterShield=true;privacy=LiveScreen.Recheck.afterReturn();
        }else if(!active()||!run.resume(now())||fast==null&&!ModelLink.live()){expire();return;}
        if(run.reading){readTop=waitingAtService=false;readOrigin=null;}
        signal(RunSignals.RESUME);events(true);c.layout(LIVE);if(!active())return;
        if(restore&&(!pinned()||!visualScope())){report="venster";c.cancel("Het gedeelde venster is gewijzigd.");return;}
        attempt=settle=0;
        last=restore?"De gebruiker heeft hervat na een afgeschermd scherm. Het vorige resultaat is onbekend.":
            "De gebruiker heeft hervat. Controleer de huidige situatie.";
        previous="";
        info("Verder","Ik kijk opnieuw.");arm=now()+280;delay(APP,280,this::observe);safety(run,run.tag());
        Live.Run r=run;
        deadline(r);
    }
    void edit(){
        if(!active())return;
        String old=run.goal;boolean demo=lab;stop();
        if(demo||c.window(true)==null){c.cancel("Live gestopt.");return;}
        c.helper.liveEdit(old);
    }
    boolean spoken(String text){
        if(asking()){
            if(!answer(text))c.helper.liveQuestion(question);
            return true;
        }
        if(!paused())return false;
        String key=Phone.key(text);
        if(key.matches("ja|doorgaan|gaverder|verder|hervat")){resume();return true;}
        if(key.matches("wacht|pauze|nee")){c.layout(LIVE_PAUSE);c.liveStatus("PAUZE");return true;}
        boolean demo=lab;Live.Prior earlier=Live.Prior.from(run.goal,guidance);stop();
        if(demo){c.cancel("Oefening gestopt.");return true;}
        if(key.matches("(?:nee)?(?:de|die|een)?(?:andere|volgende)"))text="Kies een ander zichtbaar resultaat.";
        c.helper.liveContinue(text,earlier);return true;
    }
    private void clearWork(){
        privacy=null;sharedBounds=null;
        scrollPath.clear();readOrigin=null;
        partialSlot.clear();loadingSlot.clear();
        receiptClock.cancel();observationWake.clear();pageClock.clear();findOrigin=null;seeking=false;discardPair();watchJob=redraw=pageJob=null;
        ui.removeCallbacksAndMessages(null);++scanGeneration;if(scanning!=null)scanning.cancel(true);scanning=null;
    }
    private void finish(String message,boolean ok){
        if(!active())return;
        boolean demo=lab;boolean audio=spoken;
        int steps=run.count(),turns=modelCalls,milliseconds=(int)(now()-started);
        String goal=run.goal;
        if(ok&&!demo&&!run.watch&&GoalInput.consequence(goal)){
            ok=false;report="veiligheid";
            message="Ik heb de laatste gevoelige handeling niet uitgevoerd. Controleer het scherm.";
        }
        if(demo&&ok&&(steps!=LiveLab.actions()||!LiveLab.solved())){ok=false;message="Het eindscherm is nog niet bereikt.";}
        report=demo?(ok?(LiveLab.longTest()?"keten-gelukt":LiveLab.detouring()?"omweg-gelukt":run.vision?"kleurproef-gelukt":"proef-gelukt"):"proef-gestopt"):(ok?"klaar":report.isEmpty()?"overname":report);
        boolean dismiss=ok&&silentFast&&fast!=null&&!demo;
        // Generate the footer solely from this phone's checks. The model
        // cannot supply its own verification or persist it in diagnostics.
        String basis=ok&&!demo&&!checkedFact.isEmpty()?apps[index].label+"  ·  "+checkedFact:"";
        boolean inference=interpreted||!demo&&basis.isEmpty();
        if(ok&&!demo&&!checkedFact.isEmpty()){
            signal(checkedFact.equals("Ingevoerde tekst exact teruggelezen")?RunSignals.EXACT:
                checkedFact.equals("App staat vooraan")?RunSignals.ACTIVE:
                checkedFact.equals("Zoekterm zichtbaar op de pagina")?RunSignals.RESULT:RunSignals.LABEL);
        }
        if(ok&&menus!=null&&routeScope()&&c.allApps()&&prior==null)menus.save();
        signal(!ok?RunSignals.UNFINISHED:demo?RunSignals.LAB_OK:inference?RunSignals.INFER:RunSignals.PROVEN);
        stop();
        if(dismiss){c.cancel(null);return;}
        if(demo)LiveLab.result(ok,steps,milliseconds);
        if(!c.stopReady()){c.cancel(null);return;}
        c.helper.liveResult(goal,message,ok,steps,turns,milliseconds,audio,demo,basis,inference);
    }
    void stop(){
        if(!active())return;
        if(lab&&(report.isEmpty()||report.equals("verlopen")))LiveLab.stopped();
        if(report.equals("venster"))signal(RunSignals.WINDOW);
        if(report.equals("verlopen"))signal(RunSignals.DEADLINE);
        int count=run.count();run.stop();run=null;approvedTask=null;webPlan=null;withoutImageButton=false;path=null;menus=null;pathStep=hintStep=false;draftApp=-1;createdNote=false;
        clearWork();events(false);
        retainedPause=afterShield=awaitingPage=retainedOnce=false;heldUntil=0;latestGuard=0;
        question=clarification=checkedFact="";interpreted=false;
        if(cursor!=null)cursor.close();cursor=null;
        long end=now();long[] times=timing.values(end);timing=null;ModelLink.phase(0);
        if(hasShared||lab||ModelLink.live())ModelLink.measure(
            report.isEmpty()?(lab?"proef-gestopt":"gestopt"):report,count,
            end-started,modelCalls,scans,times);
        c.helper.liveQuiet();c.liveBottom=false;
        prior=null;guidance="";fast=null;query="";fastIssued=filledOnly=calm=false;
        hasShared=false;openedRow=null;pixels=null;apps=null;last=previous=summary="";lab=false;report="";
    }
}
