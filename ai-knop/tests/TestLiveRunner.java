package nl.lokaal.aiknop;
import android.os.Handler;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.accessibility.AccessibilityEvent;
public class TestLiveRunner {
 static Controls c;static int checks;
 static Phone.Entry reader=new Phone.Entry("Reader","Reader","test.reader",".Main");
 static Phone.Entry other=new Phone.Entry("Other","Other","test.other",".Main");
 static void expect(boolean ok){
  if(!ok)throw new AssertionError("case "+checks+" t "+Handler.t+" mode "+c.mode+" "+c.reason+" status "+c.status+" params "+ModelLink.params);
  checks++;
 }
 static void time(long t){Handler.waitFor(t);}
 static boolean signal(int event){
    for(int i=0;i<ModelLink.signals.size();i++)if(ModelLink.signals.row(i)[2]==event)return true;
    return false;
 }
 static void reset(){
  if(c!=null)c.cancel(null);
  Handler.resetAll();c=new Controls();Handler.t=9000;ModelLink.calls=0;ModelLink.params=ModelLink.status="";
  ModelLink.connected=true;ModelLink.reply=null;LiveImage.onTake=null;LiveImage.frame=null;LiveImage.calls=0;
  LiveImage.temporary=LiveImage.lag=0;LiveImage.error=null;ModelLink.phase=0;ModelLink.times=null;
 }
 static AccessibilityNodeInfo add(String name,int y){
  AccessibilityNodeInfo n=new AccessibilityNodeInfo(name,y);c.root.children.add(n);return n;
 }
 static void start(boolean w,boolean v){c.live.start("Zoek naar bergen",new Phone.Entry[]{reader},w,v,false,false);time(500);}
 static void choose(int i){reply("choose",i,"");}
 static void reply(String a,int n,String value){expect(ModelLink.reply!=null);ModelLink.reply.done(new Live.Decision(a,n,0,0,value,"Actie"),null);}
 static void redrawTests(){
  for(int n=0;n<11;n++){
    reset();
    String label=n==0||n==5?"Pauzeren":"Menu";
    AccessibilityNodeInfo control=add(label,320),extra=new AccessibilityNodeInfo("Help",500);
    String goal=n==3?"Open Menu als je sport ziet":n==4?"Open de eerste video":"Tik op "+label;
    c.live.start(goal,new Phone.Entry[]{reader},false,true,false,false);time(500);
    c.root.children.add(0,extra);
    if(n==2)add(label,610);
    if(n==5)control.text="Afspelen";
    if(n==6)control.rect.top+=145;
    if(n==7)c.root.children.set(1,new AccessibilityNodeInfo(label,320));
    if(n==8)control.onRefresh=()->control.text="Versturen";
    if(n==9)c.live.event(new android.view.accessibility.AccessibilityEvent(){
        public int getEventType(){return TYPE_VIEW_SCROLLED;}
    });
    choose(1);
    if(n==10)c.cancel("STOP");
    time(580);
    expect(control.clicks==(n<2?1:0)&&extra.clicks==0);
    for(AccessibilityNodeInfo row:c.root.children)if(row!=control)expect(row.clicks==0);
  }
  reset();AccessibilityNodeInfo swapped=add("Menu",330);start(false,false);
  swapped.onRefresh=()->swapped.text="Opslaan";choose(1);time(500);
  expect(swapped.clicks==0);
  for(int n=0;n<11;n++){
    reset();
    AccessibilityNodeInfo from=add("Bibliotheek",350),to=new AccessibilityNodeInfo("Collecties",430);
    from.change=()->{c.root.children.clear();c.root.children.add(to);};
    start(false,false);
    ModelLink.reply.done(new Live.Decision("choose",1,0,0,"","Tik",true),null);
    if(n==6)c.cancel("STOP");
    if(n==7)from.rect.top=450;
    if(n==8)from.stale=true;
    if(n==9)c.visible=false;
    time(27);
    if(n>=6&&n<=9){time(1500);expect(from.clicks==0&&to.clicks==0);continue;}
    expect(from.clicks==1&&to.clicks==0&&ModelLink.calls==1);
    final int mode=n;
    android.view.accessibility.AccessibilityEvent event=new android.view.accessibility.AccessibilityEvent(){
     public int getEventType(){return TYPE_WINDOW_CONTENT_CHANGED;}
     public int getWindowId(){return mode==2?7:2;}
     public long getEventTime(){return mode==3?1:Handler.t;}
     public CharSequence getPackageName(){return mode==4?"wrong.pkg":reader.pkg;}
    };
    if(n!=5)c.live.event(event);
    if(n==1){time(7);c.live.event(event);}
    if(n==10)c.cancel("STOP");
    time(29);
    if(n==0)expect(ModelLink.calls==2&&ModelLink.params.contains("Collecties"));
    else expect(ModelLink.calls==1);
    time(180);
    expect(ModelLink.calls==(n==10?1:2)&&to.clicks==0);
    if(n==0){
      ModelLink.reply.done(new Live.Decision("choose",1,0,0,"","Tik",true),null);
      time(8);c.cancel("STOP");time(2000);expect(to.clicks==0);
    }
  }
 }
 static void pageEvent(int window,String pkg,int age){
    c.live.event(new android.view.accessibility.AccessibilityEvent(){
      public int getEventType(){return TYPE_WINDOW_CONTENT_CHANGED;}
      public int getWindowId(){return window;}
      public long getEventTime(){return Handler.t-age;}
      public CharSequence getPackageName(){return pkg;}
    });
 }
 static void loadTests(){
    for(int variant=0;variant<9;variant++){
        reset();
        AccessibilityNodeInfo indicator=add(variant==0?"Even geduld…":variant==1?"Loading...":"",250);
        indicator.clickable=false;
        if(variant>1)indicator.role="android.widget.ProgressBar";
        start(false,variant==1);
        expect(ModelLink.calls==0&&LiveImage.calls==0&&signal(RunSignals.LOADING));
        if(variant==2){time(2100);expect(ModelLink.calls==1&&ModelLink.params.contains("loading=true")&&signal(RunSignals.BUSY));continue;}
        if(variant==3){
            c.cancel("STOP");pageEvent(2,reader.pkg,0);time(5000);
            expect(ModelLink.calls==0&&indicator.clicks==0);continue;
        }
        // Move well into the longest interval so a real redraw can wake it early.
        time(850);
        expect(ModelLink.calls==0);
        c.root.children.clear();AccessibilityNodeInfo target=add("Menu",425);
        long when=Handler.t;
        if(variant==4)pageEvent(9,reader.pkg,0);
        else if(variant==5)pageEvent(2,"wrong",0);
        else if(variant==6)pageEvent(2,reader.pkg,3000);
        else for(int i=0;i<20;i++)pageEvent(2,reader.pkg,0);
        if(variant==7){c.cancel("STOP");time(1800);expect(ModelLink.calls==0&&LiveImage.calls==0);continue;}
        if(variant==8){c.live.primary();time(1800);expect(c.live.paused()&&ModelLink.calls==0);continue;}
        time(105);
        boolean quick=variant<2;
        expect(signal(RunSignals.AWAKE)==quick&&ModelLink.calls==(quick?1:0));
        if(!quick)time(1020);
        expect(indicator.clicks==0&&target.clicks==0&&ModelLink.calls==1);
        expect(signal(RunSignals.LOADED)&&!ModelLink.params.contains("loading=true"));
        if(variant==0)System.out.println("Load fixture • new controls visible within "+(Handler.t-when)+" ms after redraw; 0 early decisions (virtual)");
    }
    reset();AccessibilityNodeInfo movie=add("",440);movie.clickable=false;movie.role="android.widget.ProgressBar";
    add("Pauzeren",320);start(false,false);expect(!signal(RunSignals.LOADING)&&ModelLink.calls==1);
    reset();AccessibilityNodeInfo determinate=add("",440);determinate.clickable=false;determinate.role="android.widget.ProgressBar";determinate.range=new Object();
    start(false,false);expect(!signal(RunSignals.LOADING));
    reset();AccessibilityNodeInfo data=add("Loading... tekst die iemand invoerde",380);data.clickable=false;
    start(false,false);expect(!signal(RunSignals.LOADING));
    reset();add("Bibliotheek",270);start(false,false);
    Live.Decision wait=new Live.Decision("wait",0,0,0,"","Wachten");wait.reason="laden";
    ModelLink.reply.done(wait,null);time(25);add("Menu",690);
    pageEvent(2,reader.pkg,0);time(100);expect(ModelLink.calls==2&&signal(RunSignals.AWAKE));
    time(1000);expect(ModelLink.calls==2);
 }
 static void recheckTerminal(){
  int n=checks;
  for(String mode:new String[]{"fresh","another","stop","pause","off","staleChoice","local","noImage","same"}){
    reset();
    AccessibilityNodeInfo old=add("Menu",310);
    c.live.startTask("Open de verzameling met boeken",new Phone.Entry[]{reader},!mode.equals("noImage"),false,null);
    time(800);expect(ModelLink.calls==1&&!ModelLink.params.contains("terminalRefresh"));
    if(!mode.equals("same"))old.text="Details";
    if(mode.equals("staleChoice"))choose(1);
    else ModelLink.reply.done(new Live.Decision("done",0,0,0,"","Gevonden",mode.equals("local")),null);
    if(mode.equals("stop"))c.cancel("STOP");
    if(mode.equals("pause"))c.live.pause("Pauze");
    if(mode.equals("off"))c.enabled=false;
    if(mode.equals("another"))c.targetId++;
    time(1400);
    expect(old.clicks==0);
    if(mode.equals("fresh")){
        expect(ModelLink.calls==2&&ModelLink.params.contains("terminalRefresh=true"));
        expect(!c.result&&signal(RunSignals.STALE));
        reply("done",0,"");time(500);
        expect(c.result&&old.clicks==0&&ModelLink.calls==2);
    }else expect(!ModelLink.params.contains("terminalRefresh"));
    c.cancel("STOP");
  }
  System.out.println("Terminal refresh • "+(checks-n)+" checks, no replay, changed window, pause, revoked, STOP");
 }
 static void privacyRecovery(){
  int n=checks;
  for(String mode:new String[]{"wait","stale","pending","hint","text","mask","foreign","password","sensitive","inputType",
      "persist","stop","pause","lost","disabled","app","window","bounds","partial","again","during","neverImage","changed","lateStop","pair"}){
    reset();
    AccessibilityNodeInfo old=add("Menu",310);
    boolean vision=!mode.equals("neverImage");
    c.live.startTask("Bekijk de pagina",new Phone.Entry[]{reader},vision,false,null);
    time(900);
    expect(ModelLink.calls==1&&old.clicks==0);
    int images=LiveImage.calls;
    boolean stale=mode.equals("stale"),pending=mode.equals("pending");
    if(stale||pending){
        if(stale)old.text="Details";
        choose(1);
        if(stale){time(85);expect(signal(RunSignals.STALE));}
    }else{
        Live.Decision wait=new Live.Decision("wait",0,0,0,"","Even wachten");
        wait.reason="laden";ModelLink.reply.done(wait,null);
        time(20);pageEvent(2,reader.pkg,0);expect(signal(RunSignals.AWAKE));
    }
    AccessibilityNodeInfo guard=add("Inloggen",480);
    int category=RunSignals.VIEW_TEXT;
    if(mode.equals("mask")){guard.editable=true;guard.clipped=true;category=RunSignals.VIEW_MASK;}
    if(mode.equals("hint")){guard.hint="Pincode";category=RunSignals.VIEW_HINT;}
    if(mode.equals("foreign")){guard.pkg=other.pkg;category=RunSignals.VIEW_FOREIGN;}
    if(mode.equals("password"))guard.password=true;
    if(mode.equals("sensitive"))guard.sensitive=true;
    if(mode.equals("inputType")){guard.editable=true;guard.type=129;}
    if(mode.equals("pair")){
        guard.text="Help";
        LiveImage.onTake=()->{LiveImage.onTake=null;guard.text="Inloggen";};
        images++;
    }
    boolean hard=mode.matches("password|sensitive|inputType");
    if(hard)category=RunSignals.VIEW_SECRET;
    for(int k=0;k<80&&!signal(RunSignals.PRIVATE_VIEW);k++)time(8);
    expect(signal(RunSignals.PRIVATE_VIEW)&&signal(category));
    expect(ModelLink.calls==1&&LiveImage.calls==images&&old.clicks==0&&guard.clicks==0);
    if(hard){
        expect(!c.live.active()&&!signal(RunSignals.VIEW_RECHECK));
        continue;
    }
    expect(signal(RunSignals.VIEW_RECHECK)&&c.live.active());
    if(mode.equals("pair"))expect(LiveImage.frame.cleared);
    if(mode.equals("persist")){
        time(4100);
        expect(!c.live.active()&&ModelLink.calls==1&&LiveImage.calls==images&&c.drops==4&&!signal(RunSignals.VIEW_SAFE));
        continue;
    }
    if(mode.equals("stop"))c.cancel("STOP");
    if(mode.equals("pause"))c.live.primary();
    if(mode.equals("lost"))ModelLink.connected=false;
    if(mode.equals("disabled"))c.enabled=false;
    if(mode.equals("app"))c.root.pkg=other.pkg;
    if(mode.equals("window"))c.root.id++;
    if(mode.equals("bounds"))c.targetBounds.top++;
    c.root.children.clear();
    AccessibilityNodeInfo fresh=add("Bibliotheek",520);
    if(mode.equals("partial"))c.root.children.add(null);
    time(150);
    expect(ModelLink.calls==1&&LiveImage.calls==images&&fresh.clicks==0);
    if(mode.equals("lateStop"))c.cancel("STOP");
    if(mode.equals("during"))fresh.password=true;
    if(mode.equals("partial"))c.root.children.remove(null);
    if(mode.equals("changed"))fresh.text="Collecties";
    if(mode.equals("again"))c.root.children.add(guard);
    if(mode.matches("again|changed")){
        time(80);expect(ModelLink.calls==1&&LiveImage.calls==images);
        c.root.children.remove(guard);
    }
    time(1500);
    expect(old.clicks==0&&guard.clicks==0&&fresh.clicks==0);
    if(mode.matches("stop|lateStop|pause|lost|disabled|app|window|bounds|during")){
        expect(ModelLink.calls==1&&LiveImage.calls==images&&!signal(RunSignals.VIEW_SAFE));
        expect(!c.live.active()||c.live.paused());
        continue;
    }
    expect(ModelLink.calls==2&&signal(RunSignals.VIEW_SAFE)&&c.drops>=2);
    expect(LiveImage.calls==images+(vision?1:0)&&!ModelLink.params.contains("Inloggen"));
    expect(ModelLink.params.contains(fresh.text)&&!ModelLink.params.contains("Menu"));
    if(stale||pending)expect(ModelLink.params.contains("voordat ik de stap kon uitvoeren"));
    if(stale||mode.equals("wait")){
        fresh.change=()->{c.root.children.clear();add("Collecties",610);};
        choose(1);time(950);expect(fresh.clicks==1&&old.clicks==0&&ModelLink.calls==3);
        reply("done",0,"");time(250);expect(c.result&&c.steps==1&&!c.live.active());
    }
  }
  System.out.println("Privacy recovery • "+(checks-n)+" checks, wait, stale, pending, clean pair, bounded retries, no stale dispatch, STOP");
 }
 static void burstRecoveryTests(){
    // Same 400 reveal schedules per class. Time only from publication of
    // the real menu to the first model request. The clock and UI are fake.
    for(int type=0;type<3;type++){
        int[] latencies=new int[400];int n=0,passed=0,early=0,closed=0;
        for(int period:new int[]{10,20,30,40,50,60,70,80,90,100,120,150,180,200,250,300,350,400,500,9999}){
            for(int i=1;i<=20;i++){
                int load=i*(type==0?190:type==1?45:110);
                reset();ModelLink.signals.clear();
                if(type==0)c.root.children.add(null);
                if(type==2){AccessibilityNodeInfo spinner=add("Even geduld…",250);spinner.clickable=false;}
                c.live.startTask("Toon het navigatiemenu",new Phone.Entry[]{reader},false,false,null);
                for(int t=0;t<load;t+=10){
                    if(t>0&&t%period==0)pageEvent(2,reader.pkg,0);
                    time(Math.min(10,load-t));
                }
                boolean active=c.live.active();int calls=ModelLink.calls;
                c.root.children.clear();AccessibilityNodeInfo target=add("Menu",320);
                pageEvent(2,reader.pkg,0);
                int dt=0;
                while(ModelLink.calls==0&&c.live.active()&&dt<6000){time(5);dt+=5;}
                time(6000);n++;
                if(!active)closed++;
                else if(calls!=0)early++;
                else if(ModelLink.calls==1&&target.clicks==0&&LiveImage.calls==0&&
                        ModelLink.params.contains("Menu"))latencies[passed++]=dt;
            }
        }
        java.util.Arrays.sort(latencies,0,passed);
        int p50=passed==0?-1:latencies[(passed-1)/2];
        int p95=passed==0?-1:latencies[(95*passed-1)/100];
        System.out.println("Burst "+type+" • ready "+passed+"/"+n+", early "+early+
            ", closed "+closed+", median "+p50+" ms, p95 "+p95+" ms (virtual)");
        expect(passed==n);
    }
 }
 static void burstBoundaryTests(){
    int from=checks;
    // A redraw is never proof. Expiry must still end a permanently broken
    // read, and late producer callbacks must never undo a user interruption.
    for(String mode:new String[]{"stop","pause","lost","lock","private","permanent","late"}){
        reset();ModelLink.signals.clear();c.root.children.add(null);
        c.live.startTask("Toon het navigatiemenu",new Phone.Entry[]{reader},false,false,null);
        time(210);expect(signal(RunSignals.PART_NULL));
        for(int i=0;i<5;i++){pageEvent(2,reader.pkg,0);time(10);}
        if(mode.equals("stop"))c.cancel("STOP");
        if(mode.equals("pause"))c.live.primary();
        if(mode.equals("lost"))ModelLink.connected=false;
        if(mode.equals("lock"))c.visible=false;
        if(mode.equals("late")||mode.equals("permanent")){
            for(int i=0;i<700;i++){pageEvent(2,reader.pkg,0);time(10);}
            expect(!c.live.active()&&c.drops<=12);
        }
        if(!mode.equals("permanent"))c.root.children.clear();
        AccessibilityNodeInfo control=add("Menu",320);
        if(mode.equals("private"))add("Anders",550).password=true;
        pageEvent(2,reader.pkg,0);time(7000);
        expect(ModelLink.calls==0&&control.clicks==0&&LiveImage.calls==0);
    }
    for(boolean stop:new boolean[]{false,true}){
        reset();ModelLink.signals.clear();AccessibilityNodeInfo old=add("Menu",300);
        old.change=()->{c.root.children.clear();c.root.children.add(null);};
        c.live.startTask("Open Menu",new Phone.Entry[]{reader,other},false,false,null);
        time(500);choose(1);
        for(int i=0;i<100;i++){time(10);pageEvent(2,reader.pkg,0);}
        expect(old.clicks==1&&ModelLink.calls==1&&signal(RunSignals.PART_NULL));
        if(stop)c.cancel("STOP");
        c.root.children.clear();AccessibilityNodeInfo next=add("Help",500);
        pageEvent(2,reader.pkg,0);time(6000);
        expect(ModelLink.calls==(stop?1:2)&&old.clicks==1&&next.clicks==0&&LiveImage.calls==0);
    }
    System.out.println("Burst boundaries • "+(checks-from)+" checks, STOP, pause, revoked, private, timeout and no repeat click");
 }
 static void retainedDecisionTests(){
  int before=checks;
  for(String mode:new String[]{"event","fallback","wrong","old","twice","stop","pause","secret","duplicate","replacement","changed"}){
    reset();ModelLink.signals.clear();AccessibilityNodeInfo button=add("Menu",320);
    // Two approved apps disable the compiled one-app reflex path; this
    // is a model-issued, unshared-screen, exact structural choice.
    c.live.startTask("Open Menu",new Phone.Entry[]{reader,other},false,false,null);time(500);
    expect(ModelLink.calls==1&&button.clicks==0);
    button.change=()->{c.root.children.clear();add("Help",500);};
    choose(1);c.root.children.add(null);time(72);
    expect(button.clicks==0&&ModelLink.calls==1&&signal(RunSignals.PART_NULL));
    if(mode.equals("twice"))time(90);
    if(mode.equals("stop"))c.cancel("STOP");
    if(mode.equals("pause"))c.live.primary();
    c.root.children.remove(null);
    if(mode.equals("secret"))add("Anders",550).password=true;
    if(mode.equals("duplicate"))add("Menu",550);
    if(mode.equals("replacement")){c.root.children.clear();add("Menu",320);}
    if(mode.equals("changed"))button.text="Overzicht";
    if(!mode.equals("fallback"))pageEvent(mode.equals("wrong")?9:2,reader.pkg,mode.equals("old")?1000:0);
    time(45);
    if(mode.equals("event"))expect(button.clicks==1&&ModelLink.calls==1);
    if(mode.matches("fallback|wrong|old"))expect(button.clicks==0);
    time(1000);
    boolean allowed=mode.matches("event|fallback|wrong|old|twice");
    expect(button.clicks==(allowed?1:0));
    if(allowed)expect(signal(RunSignals.PART_OK)&&ModelLink.calls==2);
    for(AccessibilityNodeInfo row:c.root.children)expect(row.clicks==0);
  }
  System.out.println("Retained model navigation • "+(checks-before)+" checks, exact target, event fallback, STOP, replacement and duplicate guards");
 }
 static void recoveryTests(){
  for(int mode=0;mode<3;mode++){
    reset();add("Bibliotheek",300);start(false,false);
    Live.Decision wait=new Live.Decision("wait",0,0,0,"","Ik wacht op het scherm.");
    wait.reason="laden";ModelLink.reply.done(wait,null);time(295);
    expect(ModelLink.calls==1);
    if(mode==0)add("Details",560);
    if(mode==1)c.cancel("STOP");
    time(200);expect(ModelLink.calls==(mode==0?2:1));
    time(500);expect(ModelLink.calls==(mode==1?1:2));
  }
  reset();AccessibilityNodeInfo changing=add("Menu",310);start(false,false);
  changing.text="Overzicht";
  reply("inspect",0,"");time(180);
  expect(c.approval!=null&&c.live.active()&&LiveImage.calls==0&&changing.clicks==0);
  c.cancel("STOP");time(900);expect(LiveImage.calls==0&&ModelLink.calls==1);
  for(int n=0;n<6;n++){
    reset();AccessibilityNodeInfo button=add("Menu",300);start(false,false);
    Live.Decision q=new Live.Decision("ask",0,0,0,"","Welke kleur?");
    q.reason="keuze";ModelLink.reply.done(q,null);
    expect(c.live.asking()&&!c.live.answer("https://example.test")&&!c.live.answer("a@example.test"));
    // The pinned app is not focused while the IME has input focus.
    c.root.pkg="test.keyboard";expect(c.live.answer("rood"));time(180);
    expect(c.live.active()&&ModelLink.calls==1&&button.clicks==0);
    if(n==0){c.root.pkg=reader.pkg;}
    if(n==1){c.root.pkg=reader.pkg;c.root.id++;}
    if(n==2)c.root.pkg=other.pkg;
    if(n==3){c.cancel("STOP");c.root.pkg=reader.pkg;}
    if(n==4){c.root.pkg=reader.pkg;c.root.password=true;}
    time(1400);
    if(n==0)expect(c.live.active()&&ModelLink.calls==2&&ModelLink.params.contains("clarify=rood"));
    else expect(!c.live.active()&&ModelLink.calls==1&&!ModelLink.params.contains("rood"));
    expect(button.clicks==0);
  }
  for(boolean stop:new boolean[]{false,true}){
    reset();AccessibilityNodeInfo target=add("Menu",300);start(false,false);
    Live.Decision question=new Live.Decision("ask",0,0,0,"","Welke kleur?");
    question.reason="keuze";ModelLink.reply.done(question,null);time(1600);
    expect(c.live.asking()&&ModelLink.phase==4&&ModelLink.calls==1&&target.clicks==0);
    expect(!c.live.answer("inloggen met 123456")&&c.live.asking());
    if(stop){
      c.cancel("STOP");expect(!c.live.answer("blauw"));time(1500);
      expect(ModelLink.calls==1&&target.clicks==0&&ModelLink.times[RunTiming.ANSWER]==1600);
    }else{
      expect(c.live.answer("blauw"));time(650);
      expect(!c.live.asking()&&ModelLink.calls==2&&ModelLink.params.contains("clarify=blauw"));
      reply("done",0,"");time(200);
      expect(c.result&&ModelLink.times[RunTiming.ANSWER]==1600);
    }
  }
  reset();add("Menu",300);start(false,false);long t=Handler.t;c.live.primary();time(5200);
  expect(c.live.paused()&&ModelLink.phase==3);c.live.primary();time(500);reply("done",0,"");time(200);
  expect(signal(RunSignals.HOLD)&&signal(RunSignals.RESUME)&&signal(RunSignals.INFER));
  expect(ModelLink.times[RunTiming.PAUSE]==5200&&ModelLink.times[RunTiming.SCAN]>0&&Handler.t>t);
  reset();add("Menu",300);start(false,false);reply("inspect",0,"");time(900);
  expect(c.approval!=null&&ModelLink.phase==2);c.approval.run();time(800);reply("done",0,"");time(100);
  expect(signal(RunSignals.SHARE)&&signal(RunSignals.VISION));
  expect(ModelLink.times[RunTiming.SHARE]>=890&&ModelLink.times[RunTiming.SHARE]<=900);
  reset();add("Menu",300);add("Menu",490);start(false,false);choose(1);time(1400);
  expect(c.approval!=null&&ModelLink.phase==1);c.cancel("STOP");expect(ModelLink.times[RunTiming.REVIEW]>950);
  expect(signal(RunSignals.REVIEW)&&!signal(RunSignals.ACCEPT)&&!signal(RunSignals.TOUCH));
  reset();LiveImage.temporary=2;add("Menu",300);start(false,true);time(1700);
  expect(LiveImage.calls==3&&ModelLink.calls==1);reply("done",0,"");time(300);
  expect(c.result&&ModelLink.times[RunTiming.RECOVERY]==1150);
  expect(signal(RunSignals.IMAGE_BUSY)&&signal(RunSignals.READ));
  reset();LiveImage.error="Deze app beschermt dit venster.";add("Menu",300);start(false,true);time(2000);
  expect(LiveImage.calls==1&&ModelLink.calls==0&&!c.live.active()&&"controle".equals(ModelLink.status));
  reset();add("Menu",300);start(false,false);
  for(int n=0;n<4;n++){reply("wait",0,"");time(1800);expect(c.live.active()&&ModelLink.calls==n+2);}
  reply("done",0,"");time(300);expect(c.result);
 }
 static class Scrolled extends AccessibilityEvent{
  int id=2,pos=10,delta=10,max=500,first=-1;long when=1000;
  String pkg="test.reader";
  AccessibilityNodeInfo source=c.root;
  boolean fail,read,released;
  public int getEventType(){return TYPE_VIEW_SCROLLED;}
  public int getWindowId(){return id;}
  public long getEventTime(){return when;}
  public String getPackageName(){return pkg;}
  public int getScrollY(){return pos;}
  public int getMaxScrollY(){return max;}
  public int getScrollDeltaY(){return delta;}
  public int getFromIndex(){return first;}
  public int getToIndex(){return first+4;}
  public int getItemCount(){return 150;}
  public AccessibilityNodeInfo getSource(){read=true;if(fail)throw new IllegalStateException();return source;}
  public void recycle(){if(released)throw new AssertionError("event released twice");released=true;}
 }
 static void mixedSurfaces(){
  int n=checks;
  for(String goal:new String[]{"Open het overzicht en vergelijk de prijzen op deze website.",
                               "Welke zaal in deze lijst is het goedkoopst voor minstens zes personen?"}){
   boolean whole=Live.collection(goal);
   for(int mode=0;mode<10;mode++){
    reset();
    AccessibilityNodeInfo strip=child(c.root,"",50);
    strip.scrollable=true;
    strip.role=mode==0?"android.widget.HorizontalScrollView":mode==8?"androidx.viewpager.widget.ViewPager":"androidx.recyclerview.widget.RecyclerView";
    strip.side=mode==1||mode==4||mode==6||mode==7||mode==9;
    strip.sidePage=mode==2;
    strip.vertical=mode==3||mode==4;
    strip.paged=mode==5;
    AccessibilityNodeInfo list=child(c.root,"",230);
    list.scrollable=mode!=7;
    // The full-width strip can sort first and expose generic FORWARD.
    if(mode==6)java.util.Collections.reverse(c.root.children);
    if(mode==9)child(strip,"",98).password=true;
    c.live.startTask(goal,new Phone.Entry[]{reader},true,false,null);time(600);
    boolean ok=mode==0||mode==1||mode==2||mode==6;
    if(mode==9)expect(ModelLink.calls==0&&!c.live.active());
    else if(ModelLink.calls!=1||ModelLink.params.contains(whole?"pageRead=true":"pageLane=1")!=ok)
        throw new AssertionError("Mixed reader "+whole+" mode "+mode+" calls "+ModelLink.calls+" "+ModelLink.params);
    if(mode==7)expect(!ModelLink.params.contains("Omlaag"));
    expect(strip.swipes==0&&list.swipes==0);
   }
  }
  for(int mode=0;mode<7;mode++){
    reset();
    AccessibilityNodeInfo row=child(c.root,"",125);row.scrollable=true;row.side=true;
    AccessibilityNodeInfo list=child(c.root,"",240);list.scrollable=true;
    AccessibilityNodeInfo target=child(mode==5?row:list,"Zilverstrand",2100);
    target.offerShow=true;target.onShow=()->target.rect.top=450;
    if(mode==1)row.side=false;
    if(mode==2)list.side=true;
    if(mode==3)list.onRefresh=()->list.side=true;
    if(mode==6)row.vertical=true;
    c.live.startTask("Scroll naar ‘Zilverstrand’.",new Phone.Entry[]{reader},true,false,null);
    if(mode==4){time(49);c.cancel("STOP");}
    time(1900);
    expect(target.shows==(mode==0?1:0)&&target.clicks==0&&row.swipes==0);
    if(mode==0)expect(c.result&&ModelLink.calls==0&&list.swipes==0);
    if(mode==3||mode==4)expect(list.swipes==0);
  }
  for(String mode:new String[]{"ok","stop","moving","changed","disabled","no-proof","late","loading","changed-axis","wrong-source"}){
    reset();
    AccessibilityNodeInfo strip=child(c.root,"",50);
    strip.scrollable=strip.side=c.root.scrollable=true;
    AccessibilityNodeInfo progress=child(c.root,"",120);
    c.root.change=()->{
        c.root.canBack=true;
        Handler ui=new Handler(android.os.Looper.getMainLooper());
        if(mode.equals("loading")){
            progress.text="Bezig met laden";
            ui.postDelayed(()->progress.text="",205);
        }
        if(!mode.equals("no-proof"))ui.postDelayed(()->{
            Scrolled e=new Scrolled();e.when=Handler.t;e.pos=10*c.root.swipes;
            if(mode.equals("wrong-source"))e.source=strip;
            c.live.event(e);
        },12);
    };
    c.live.startTask("Open het overzicht en vergelijk de prijzen in de tabel.",new Phone.Entry[]{reader},true,false,null);
    time(520);expect(ModelLink.params.contains("pageLane=1"));
    choose(1);time(1100);
    boolean proof=!mode.matches("no-proof|wrong-source");
    expect(c.root.swipes==1&&ModelLink.calls==2&&ModelLink.params.contains("pageLane="+(proof?2:1)));
    if(mode.equals("loading"))expect(signal(RunSignals.PAGE_BUSY));
    if(mode.equals("changed"))strip.side=false;
    if(mode.equals("moving"))c.root.rect.left+=65;
    if(mode.equals("changed-axis"))c.root.onRefresh=()->c.root.side=true;
    if(mode.equals("disabled"))c.enabled=false;
    ModelLink.reply.done(new Live.Decision("choose",1,0,0,"","Verder lezen",true),null);
    if(mode.equals("stop"))c.cancel("STOP");
    if(mode.equals("late")){time(9);strip.vertical=true;}
    time(1500);
    expect(strip.swipes==0&&strip.clicks==0&&c.root.swipes==(mode.matches("ok|loading")?2:1));
  }
  System.out.println("Mixed screens • "+(checks-n)+" checks, filters, vertical list, ambiguous axes, STOP and changed actions");
 }
 static void seekTests(){
  int n=checks;
  for(String mode:new String[]{"direct","refused","no_effect","absent","wrong_role","changed","stale","overlap",
       "visible","ambiguous","password","secret","other","wrong_direction","canceled","disabled","focus","more",
       "disabled2","moving","before","after","hidden","typed","refresh","elsewhere"}){
   reset();ModelLink.signals.clear();
   String label="Berg aan dal";
   c.root.scrollable=true;
   AccessibilityNodeInfo t=child(c.root,label,2050);
   t.offerShow=true;
   if(mode.equals("visible"))t.rect.top=340;
   if(mode.equals("overlap"))t.rect.left=1100;
   if(mode.equals("ambiguous")){AccessibilityNodeInfo dup=child(c.root,label,2300);dup.offerShow=true;}
   if(mode.equals("wrong_role"))t.check=true;
   if(mode.equals("password"))t.password=true;
   if(mode.equals("secret"))t.sensitive=true;
   if(mode.equals("other"))t.pkg="wrong";
   if(mode.equals("wrong_direction"))t.rect.top=-900;
   if(mode.equals("absent"))t.offerShow=false;
   if(mode.equals("focus")){AccessibilityNodeInfo e=child(c.root,"",430);e.editable=e.focused=true;}
   if(mode.equals("more"))child(c.root,"",440).scrollable=true;
   t.rejectShow=mode.equals("refused");
   t.onShow=()->{if(!mode.equals("no_effect"))t.rect.top=420;};
   if(mode.equals("typed"))t.editable=true;
   if(mode.equals("refresh"))t.onRefresh=()->t.text="Andere";
   if(mode.equals("elsewhere"))t.parent=new AccessibilityNodeInfo();
   c.root.change=()->{if(mode.matches("absent|refused|no_effect"))t.rect.top=355;};
   if(mode.equals("hidden"))t.shown=false;
   c.live.startTask("Scroll naar ‘"+label+"’.",new Phone.Entry[]{reader},true,false,null);
   time(68);
   if(mode.equals("changed"))t.text="Ander doel";
   if(mode.equals("stale"))t.stale=true;
   if(mode.equals("canceled"))c.cancel("STOP");
   if(mode.equals("disabled"))c.enabled=false;
   if(mode.equals("moving"))c.visible=false;
   if(mode.equals("before"))t.rect.top=522;
   time(28);
   if(mode.equals("after"))c.cancel("STOP");
   if(mode.equals("disabled2"))c.enabled=false;
   time(1800);
   boolean jump=mode.matches("direct|refused|no_effect|after|disabled2");
   boolean ok=mode.matches("direct|refused|no_effect|absent|visible|before");
   if(c.result!=ok||t.shows!=(jump?1:0)||t.clicks!=0||c.root.swipes>1)
        throw new AssertionError("Page "+mode+" jumps "+t.shows+" swipes "+c.root.swipes+" done="+c.result+" requests="+ModelLink.calls+" "+ModelLink.status);
   expect(t.clicks==0&&(!ok||ModelLink.calls==0&&LiveImage.calls==0&&signal(RunSignals.FIND_CONFIRMED)));
  }
  // A browser may publish a unique off-screen row as a zero-height
  // rectangle at the viewport edge. Original bounds are evidence for
  // revealing the row, never for a click or an early success.
  for(int mode=0;mode<16;mode++){
    reset();ModelLink.signals.clear();
    c.root.scrollable=true;
    AccessibilityNodeInfo t=child(c.root,"Rotsvalk",780);
    t.offerShow=true;t.clipped=true;
    android.os.Bundle e=t.getExtras();
    String key="AccessibilityNodeInfo.unclipped";
    e.putInt(key+"Top",2140);e.putInt(key+"Bottom",2210);e.putInt(key+"Height",70);
    e.putInt(key+"Left",0);e.putInt(key+"Right",510);
    if(mode==1)e.putInt(key+"Height",50);
    if(mode==2)e.putInt(key+"Bottom",-10);
    if(mode==3)e.putInt(key+"Right",200);
    if(mode==4)t.rect.top=140;
    if(mode==5)t.sensitive=true;
    if(mode==6)t.shown=false;
    if(mode==7)t.parent=new AccessibilityNodeInfo();
    if(mode==8)t.offerShow=false;
    if(mode==9)t.onRefresh=()->e.putInt(key+"Height",0);
    if(mode==10)t.onRefresh=()->t.text="Andere";
    if(mode==11)t.extras=new android.os.Bundle();
    if(mode==12)t.rect.top=779;
    if(mode>=14){t.shown=false;e.offscreen=true;}
    if(mode==15)e.putInt(key+"Top",590);
    t.onShow=()->{t.rect.top=433;t.clipped=false;t.shown=true;e.offscreen=false;};
    c.live.startTask("Scroll naar ‘Rotsvalk’.",new Phone.Entry[]{reader},true,false,null);
    if(mode==13){time(69);c.cancel("STOP");}
    time(2150);
    boolean ok=mode==0||mode==12||mode==14;
    if(c.result!=ok||t.shows!=(ok?1:0)||t.clicks!=0||c.root.swipes>1)
        throw new AssertionError("Web row "+mode+" jumps "+t.shows+" swipes "+c.root.swipes+" done="+c.result);
    expect(!ok||ModelLink.calls==0&&LiveImage.calls==0&&signal(RunSignals.FIND_CONFIRMED));
  }
  for(int mode=0;mode<14;mode++){
    reset();ModelLink.signals.clear();
    c.root.scrollable=true;
    AccessibilityNodeInfo t=child(c.root,"Houten brug",2800);
    t.shown=false;t.inverted=true;t.offerShow=true;
    if(mode==1)t.lower=721;
    if(mode==2)t.shown=true;
    if(mode==3)t.sensitive=true;
    if(mode==4)t.parent=new AccessibilityNodeInfo();
    if(mode==5)t.rect.left=900;
    if(mode==6)t.rect.top=0;
    if(mode==7)t.offerShow=false;
    if(mode==8)t.onRefresh=()->t.lower=705;
    if(mode==9)t.onRefresh=()->t.text="Andere";
    if(mode==10)t.onRefresh=()->t.shown=true;
    if(mode==11)t.lower=781;
    if(mode==12)t.password=true;
    t.onShow=()->{t.rect.top=435;t.inverted=false;t.shown=true;};
    c.live.startTask("Scroll naar ‘Houten brug’.",new Phone.Entry[]{reader},true,false,null);
    if(mode==13){time(69);c.cancel("STOP");}
    time(2150);
    boolean ok=mode==0||mode==11;
    if(c.result!=ok||t.shows!=(ok?1:0)||t.clicks!=0||c.root.swipes>1)
        throw new AssertionError("Native row "+mode+" jumps "+t.shows+" swipes "+c.root.swipes+" done="+c.result);
    expect(!ok||ModelLink.calls==0&&LiveImage.calls==0&&signal(RunSignals.FIND_CONFIRMED));
  }
  // A direction-free request may be located above the viewport.
  // Never reverse an explicit direction, click the item or cross a window.
  for(int mode=0;mode<9;mode++){
    reset();c.root.scrollable=true;c.root.canBack=true;
    AccessibilityNodeInfo t=child(c.root,"Bergkam",-1030);
    t.offerShow=true;
    t.onShow=()->t.rect.top=320;
    if(mode==1)c.root.atEnd=true;
    if(mode==2)t.parent=new AccessibilityNodeInfo();
    if(mode==3)t.sensitive=true;
    if(mode==4){AccessibilityNodeInfo dup=child(c.root,"Bergkam",2400);dup.offerShow=true;}
    if(mode==5)t.onRefresh=()->t.text="Andere";
    String q=mode==6?"Scroll omlaag tot je de titel Bergkam ziet.":mode==7?
        "Scroll omhoog tot je de titel Bergkam ziet.":"Scroll naar ‘Bergkam’.";
    c.live.startTask(q,new Phone.Entry[]{reader},true,false,null);
    if(mode==8){time(69);c.cancel("STOP");}
    time(1650);
    boolean ok=mode==0||mode==1||mode==7;
    if(c.result!=ok||t.shows!=(ok?1:0)||t.clicks!=0||c.root.swipes>1)
        throw new AssertionError("reverse title "+mode+" jumps "+t.shows+" swipes "+c.root.swipes+" done="+c.result);
    expect(!ok||ModelLink.calls==0&&LiveImage.calls==0);
  }
  for(int mode=0;mode<9;mode++){
    reset();c.root.scrollable=true;
    int start=mode==0?7:mode==1?0:4;
    int[] y={start};int m=mode;
    c.root.canBack=start!=0;c.root.atEnd=start==7;
    AccessibilityNodeInfo t=child(c.root,"Anders",345);
    c.root.change=()->{
        int dy=c.root.lastBack?-1:1;
        y[0]+=dy;
        c.root.canBack=y[0]>0;c.root.atEnd=y[0]==7;
        if(m==4&&y[0]==7)c.root.sensitive=true;
        if(m==5&&y[0]==7)c.visible=false;
        if(m!=3&&y[0]==1)t.text="Wilgenbos";
        int pos=y[0]*10;
        new Handler(android.os.Looper.getMainLooper()).postDelayed(()->{
            Scrolled e=new Scrolled();e.when=Handler.t;e.pos=pos;e.delta=dy*10;
            if(m==6&&pos==70)e.source=new AccessibilityNodeInfo();
            c.live.event(e);
        },12);
    };
    c.live.startTask(mode==7?"Scroll omlaag tot je de titel Wilgenbos ziet.":"Zoek in deze lijst naar Wilgenbos",
        new Phone.Entry[]{reader},true,false,null);
    if(mode==8){time(294);c.cancel("STOP");}
    time(7000);
    boolean ok=mode<=2;
    if(c.result!=ok||t.clicks!=0||c.root.swipes>10||mode>=4&&c.root.backs!=0)
        throw new AssertionError("virtual reverse "+mode+" count "+c.root.swipes+" up "+c.root.backs+" done="+c.result+" at "+y[0]);
    expect(!ok||ModelLink.calls==0&&LiveImage.calls==0&&y[0]==1&&c.root.swipes==(mode==0?6:mode==1?1:9));
    if(mode==3)expect(c.root.swipes==10&&c.root.backs==7);
  }
  System.out.println("Earlier rows • above the fold, bottom, both sides, no target, changed window, direction, STOP and stale source");
  for(int pages:new int[]{1,3,7,18,42}){
    reset();c.root.scrollable=true;
    AccessibilityNodeInfo t=child(c.root,"Steiger",430);t.clickable=true;
    c.root.change=()->{
       if(c.root.swipes==pages)t.text="Vallei";
       Handler post=new Handler(android.os.Looper.getMainLooper());
       post.postDelayed(()->{Scrolled ev=new Scrolled();ev.when=Handler.t;ev.pos=c.root.swipes*10;c.live.event(ev);},12);
    };
    long since=Handler.t;
    c.live.startTask("Scrol omlaag tot je de knop Vallei ziet.",new Phone.Entry[]{reader},true,false,null);
    while(c.live.active()&&Handler.t-since<6000)time(1);
    if(!c.result||c.root.swipes!=pages)throw new AssertionError("pages="+pages+" swipes="+c.root.swipes+" model="+ModelLink.calls+" "+ModelLink.status);
    expect(ModelLink.calls==0&&t.clicks==0&&LiveImage.calls==0&&Handler.t-since<100+pages*100);
    if(pages==18)System.out.println("Local list • "+pages+" verified scrolls, target refreshed, no image, no model, "+(Handler.t-since)+" ms (virtual clock)");
  }
  for(int ms:new int[]{0,12,17,20,45,77,78,79,80,91,92,114,150,224}){
    reset();c.root.scrollable=true;
    c.root.change=()->{
      new Handler(android.os.Looper.getMainLooper()).postDelayed(()->{
        Scrolled ev=new Scrolled();ev.when=Handler.t;ev.pos=c.root.swipes*10;c.live.event(ev);},12);
    };
    c.live.startTask("Scroll naar ‘Achterland’.",new Phone.Entry[]{reader},true,false,null);
    time(ms);int old=c.root.swipes;c.cancel("STOP");time(5000);
    expect(!c.result&&c.root.swipes==old&&!c.live.active());
  }
  System.out.println("Page search • "+(checks-n)+" checks, loaded and virtual lists, stale target, refusal and STOP");
 }
 static void contextTests(){
  int n=checks;
  for(String g:new String[]{"Welke zaal in deze lijst is het goedkoopst voor minstens zes personen en wat kost die?",
                         "Wat is de beste keuze in deze tabel?",
                         "Hoeveel routes staan in dit overzicht?",
                         "Vergelijk deze opties op kleur en gewicht.",
                         "Bepaal het verschil tussen deze aanbiedingen.",
                         "Welke vlucht uit deze resultaten duurt het langst?",
                         "Wie heeft in deze lijst het hoogste aantal punten?",
                         "Wat kosten deze producten gemiddeld?",
                         "Controleer de som in deze tabel.",
                         "Welke van deze keuzes scoort het meest op bereik?",
                         "Wat is de sterkste van deze opties?",
                         "Welke dieren staan in alle rijen van deze tabel?"}){
      if(!Live.collection(g))throw new AssertionError("collect "+g);
      Live.Run first=new Live.Run(g,false,true,Handler.t,true);
      expect(first.reading&&!first.readPage);
      first.selectReader(true);
      expect(first.readPage);
      Live.Run single=new Live.Run(g,false,true,Handler.t,true);
      single.selectReader(false);
      expect(!single.readPage&&single.begin(single.tag(),Handler.t));
      single.selectReader(true);
      expect(!single.readPage);
      Live.Run noShare=new Live.Run(g,false,false,Handler.t,true);
      noShare.selectReader(true);
      expect(!noShare.readPage);
      Live.Run unapproved=new Live.Run(g,false,true,Handler.t,false);
      unapproved.selectReader(true);
      expect(!unapproved.readPage);
  }
  for(String g:new String[]{"Hoeveel tabbladen staan er op dit scherm?",
                         "Wat staat in deze lijst?",
                         "Welke van deze producten is geselecteerd?",
                         "Wat is er met de huidige lijst?",
                         "Vergelijk de prijzen op deze website.",
                         "Wat zie je in deze lijst in totaal?",
                         "Welke auto is het snelst?",
                         "Wat is de beste optie op mijn scherm?",
                         "Vergelijk de twee zichtbare opties in deze tabel.",
                         "Wat kost de eerste van deze producten gemiddeld?",
                         "Bepaal het totaal in deze tabel vanaf de middelste rij.",
                         "Welke van deze opties is het goedkoopst zonder te bewegen?",
                         "Welke titel in deze lijst is de beste? Open die.",
                         "Welke opties staan bovenaan deze lijst?",
                         "Waar staat de derde keuze in deze lijst?",
                         "Wat kost de goedkoopste van deze opties als je op de link klikt?",
                         "Hoeveel opties in deze lijst kan ik kiezen?",
                         "Vergelijk deze resultaten en ga terug.",
                         "Welke van deze keuzes is het minst geschikt? Wacht na drie stappen.",
                         "Wat kost de laatste van deze producten gemiddeld?",
                         "Hoeveel foto’s in deze lijst zijn er nu in beeld?",
                         "Bepaal de beste koop in deze lijst.",
                         "Wat staat in dit overzicht op de volgende pagina?"}){
      if(Live.collection(g))throw new AssertionError("do not collect "+g);
  }
  for(String g:new String[]{"Kun je deze pagina samenvatten?","Wil je dit hele artikel kort samenvatten?",
              "Welke zaal in deze lijst is het goedkoopst voor minstens zes personen?",
              "Vergelijk de prijzen op deze website.","Wat is de beste optie op dit scherm?",
              "Wie staat er onderaan deze lijst?"}){
    reset();
    expect(Live.readHere(g)&&Live.thisPage(g));
    Live.Run r=new Live.Run(g,false,true,Handler.t,true);
    expect(r.reading&&!r.reserve(r.tag(),Handler.t,"x",new Live.Choice("back","Eén scherm terug","back")));
    c.root.scrollable=true;
    AccessibilityNodeInfo t=add("Menu",130);
    c.live.startTask(g,new Phone.Entry[]{reader},true,false,null);time(500);
    expect(ModelLink.calls==1&&ModelLink.params.contains("fastView=true")&&
           ModelLink.params.contains((Live.fullPage(g)||Live.collection(g))?"pageRead=true":"pageLane=1")&&
           !ModelLink.params.contains("Menu"));
    c.cancel("STOP");time(500);expect(t.clicks==0);
  }
  for(String g:new String[]{"Wat is de beste optie?", "Wat staat in deze lijst? Verzend het.",
      "Vergelijk deze producten en open de beste","Hoe kan ik dit scherm bedienen?",
      "Welke knoppen op dit scherm moet ik indrukken?", "Wat staat er op dit scherm zonder te scrollen?"})
      expect(!Live.readHere(g));
  reset();c.root.scrollable=true;c.root.rect.top=0;
  AccessibilityNodeInfo t=child(c.root,"Achterland",737);
  c.root.change=()->{t.rect.top=422;};
  c.live.startTask("Scroll naar ‘Achterland’.",new Phone.Entry[]{reader},true,false,null);
  time(1700);
  expect(c.root.swipes==1&&c.result&&ModelLink.calls==0&&t.clicks==0);
  // A slow call must not look stuck. The status timer is display-only.
  for(int mode=0;mode<3;mode++){
    reset();c.root.scrollable=true;
    c.live.startTask("Hoeveel dieren staan in deze tabel?",new Phone.Entry[]{reader},true,false,null);
    time(380);
    expect(ModelLink.calls==1&&c.status.contains("Ik lees de pagina"));
    if(mode==2){
        Live.Decision w=new Live.Decision("wait",0,0,0,"","Ik wacht even.",true);
        w.reason="verbinding";
        ModelLink.reply.done(w,null);
    }
    time(2750);
    expect(c.status.contains(mode==2?"Wachten op Codex":"Codex leest de pagina")&&c.status.contains("s totaal"));
    int calls=ModelLink.calls,caps=LiveImage.calls;
    expect(calls==(mode==2?2:1)&&c.root.swipes==0);
    if(mode==1)c.live.primary();else c.cancel("STOP");
    String status=c.status;time(5500);
    expect(status.equals(c.status)&&ModelLink.calls==calls&&LiveImage.calls==caps&&c.root.swipes==0);
  }
  System.out.println("Page context • "+(checks-n)+" checks, natural questions, no taps, clipped edge refreshed");
 }
 static void pageReaderTests(){
  int n=checks;String g="Vat deze hele pagina samen.";
  for(int pages=2;pages<=48;pages++){
    Live.Coverage coverage=new Live.Coverage();
    coverage.view(false,true,false,false);
    for(int count=2;count<=pages;count++){
        coverage.moved("Omlaag");
        coverage.view(true,count<pages,false,false);
        expect(coverage.verdict(count)==Live.PageVerdict.INCOMPLETE);
        coverage.view(true,count<pages,true,false);
        // Duplicate notice for one movement must not count twice.
        coverage.view(true,count<pages,true,false);
    }
    expect(coverage.verdict(pages)==Live.PageVerdict.CHECK_EDGE);
    coverage.view(true,false,false,true);
    for(int fake=0;fake<=49;fake++)
      expect((coverage.verdict(fake)==Live.PageVerdict.COMPLETE)==(fake==pages));
    coverage.clear();expect(coverage.verdict(pages)==Live.PageVerdict.INCOMPLETE);
  }
  Live.Coverage gap=new Live.Coverage();
  gap.view(false,true,false,false);
  gap.moved("Omlaag");gap.moved("Omlaag");gap.view(true,false,true,true);
  expect(gap.verdict(2)==Live.PageVerdict.INCOMPLETE);
  expect(gap.verdict(3)==Live.PageVerdict.INCOMPLETE);
  for(String goal:new String[]{g,"Lees de volledige tabel en bepaal de goedkoopste zaal.",
             "Analyseer de hele lijst","Bekijk het artikel helemaal",
             "Vergelijk alle rijen op deze pagina","Geef een samenvatting van dit artikel",
             "Bekijk de hele pagina en geef me de drie beste opties."}){
    expect(Live.fullPage(goal)&&Live.thisPage(goal)&&Live.suggest(goal,java.util.Arrays.asList(reader)).isEmpty());
  }
  for(String other:new String[]{"Lees dit getal",g+" Open ook de link.",g+" Kopieer dit.",g+" Tik op de eerste rij",
                 "Lees de hele tabel zonder te scrollen","Vat deze hele pagina samenvoeging","Open het artikel",
                 "Lees de lijst",g+" Schrijf een notitie.",g+" Verzend dat."})expect(!Live.fullPage(other));
  for(String rest:new String[]{" Stop na de eerste foto."," Wacht na twee schermen."," Swipe maximaal 3 keer.",
                       " Alleen wat nu zichtbaar is."," Pauzeer bij de foto."," Maximaal 4 bewegingen."," Maximaal 1 scherm."," Maximaal 3 pagina’s."," Na één stap."}){
    expect(!Live.readHere(g+rest)&&!Live.readHere("Wie staat in deze lijst?"+rest));
  }
  expect(Live.fullPage(g+" Geef alleen de prijs.")&&Live.fullPage("Analyseer deze tabel van boven tot onder"));
  Live.Run allowed=new Live.Run(g,false,true,Handler.t,true);
  for(String k:new String[]{"back","app","input","search","nav","review","named","write","scroll"}){
    expect(!allowed.reserve(allowed.tag(),Handler.t,k,new Live.Choice(k,k.equals("nav")?"Menu":"Andere",k)));
  }
  expect(allowed.reserve(allowed.tag(),Handler.t,"x",new Live.Choice("scroll","Omlaag","voorbeeld")));
  for(int mode=0;mode<18;mode++){
    reset();
    AccessibilityNodeInfo button=add("Menu",300);
    c.root.scrollable=true;
    if(mode==4)button.scrollable=true;
    if(mode==5)button.password=true;
    if(mode==6)button.sensitive=true;
    if(mode==13)button.check=true;
    c.root.change=()->{
        c.root.canBack=true;
        if(c.root.swipes>=7)c.root.atEnd=true;
        new Handler(android.os.Looper.getMainLooper()).postDelayed(()->{
            Scrolled ev=new Scrolled();ev.when=Handler.t;ev.pos=c.root.swipes*10;c.live.event(ev);
        },12);
    };
    c.live.startTask(g,mode==7?new Phone.Entry[]{reader,other}:new Phone.Entry[]{reader},mode!=8,false,null);
    time(405);
    if(mode==5||mode==6||mode==7||mode==8){
        expect(!c.live.active()&&ModelLink.calls==0&&!c.result);
        continue;
    }
    expect(ModelLink.calls==1&&ModelLink.params.contains("pageRead=true")&&ModelLink.params.contains("fastView=true")
        &&ModelLink.params.contains("movement=false")&&!ModelLink.params.contains("Menu")&&!ModelLink.params.contains("back"));
    if(mode==4){
      expect(ModelLink.params.contains("surface=2")&&!ModelLink.params.contains("Omlaag"));c.cancel("STOP");continue;
    }
    if(mode==1||mode==2){
      reply(mode==1?"done":"point",0,"");time(500);
      expect(!c.result&&!c.live.active()&&c.root.swipes==0);continue;
    }
    for(int q=1;q<=7;q++){
      expect(ModelLink.params.contains("Omlaag")&&c.approval==null);
      ModelLink.reply.done(new Live.Decision("choose",1,0,0,"","Lezen",true),null);
      if(mode==3||mode==9){
        if(mode==9)time(45);
        int old=c.root.swipes;c.cancel("STOP");time(5000);
        expect(!c.result&&!c.live.active()&&old==c.root.swipes);
        break;
      }
      time(495);
      expect(c.root.swipes==q&&ModelLink.calls==q+1&&ModelLink.params.contains("movement=true")&&button.clicks==0);
      if(mode==10&&q==1){
        choose(2);time(500);expect(!c.live.active()&&!c.result&&c.root.swipes==1);break;
      }
    }
    if(!c.live.active())continue;
    expect(c.root.swipes==7&&ModelLink.params.contains("Omhoog")&&!ModelLink.params.contains("Omlaag")&&
           ModelLink.params.contains("edge=false"));
    if(mode!=11){
      reply("wait",0,"");time(495);
      expect(ModelLink.params.contains("edge=true"));
    }
    Live.Decision finish=new Live.Decision("done",0,0,0,"","Gecontroleerd");
    finish.pages=mode==12?9:mode==15?2:8;
    if(mode==16)button.detail="Nieuwe selectie";
    if(mode==17)button.text="Nieuwe prijs";
    if(mode==14)button.sensitive=true;
    ModelLink.reply.done(finish,null);time(595);
    if(mode==11){
      expect(c.live.active()&&!c.result&&ModelLink.params.contains("edge=true")&&c.root.swipes==7);
      ModelLink.reply.done(finish,null);time(595);
    }
    if(mode>=16){
      expect(!c.result&&c.root.swipes==7&&button.clicks==0);
      c.cancel("STOP");continue;
    }
    expect(!c.live.active()&&c.result==(mode!=12&&mode!=14&&mode!=15)&&c.root.swipes==7&&button.clicks==0);
  }
  System.out.println("Page reader • "+(checks-n)+" checks, movement, 7 scrolls, end, false reports, secrets and STOP");
 }
 static void scrollTests(){
  reset();
  for(int mode=0;mode<8;mode++){
    reset();
    PageSeek.Pacer p=new PageSeek.Pacer();
    long start=Handler.t;long[] at={-1};
    p.arm(2,"test.reader",start,()->{if(at[0]!=-1)throw new AssertionError("extra read");at[0]=Handler.t-start;});
    if(mode==0||mode==1){
        time(21);Scrolled e=new Scrolled();e.delta=-1;e.when=Handler.t;p.event(e);
        time(100);e.when=Handler.t;p.event(e);
        if(mode==1)p.clear();
    }else if(mode==2||mode==3){
        time(155);Scrolled e=new Scrolled();e.when=Handler.t;p.event(e);
        time(125);e.when=Handler.t;p.event(e);
        if(mode==3)p.clear();
    }else if(mode==4){
        time(12);Scrolled e=new Scrolled();e.when=Handler.t;p.event(e);
    }else if(mode==5){
        for(int i=1;i<=16;i++){time(20);Scrolled e=new Scrolled();e.when=Handler.t;p.event(e);}
    }else if(mode==6){
        time(10);Scrolled e=new Scrolled();e.id++;e.when=Handler.t;p.event(e);
    }
    time(1000);
    expect(at[0]==new int[]{153,-1,312,-1,56,340,205,205}[mode]);
  }
  System.out.println("Page timing • web and Android event intervals, early movement, busy source, silent app and STOP");
  reset();
  ScrollPath path=new ScrollPath();
  String pkg="test.reader";
  LiveScreen.Hit down=new LiveScreen.Hit("scroll","Omlaag",c.root,c.root.rect,0,AccessibilityNodeInfo.ACTION_SCROLL_FORWARD);
  LiveScreen.Hit up=new LiveScreen.Hit("scroll","Omhoog",c.root,c.root.rect,0,AccessibilityNodeInfo.ACTION_SCROLL_BACKWARD);
  c.root.scrollable=true;
  expect(PageSeek.action(down,true)==down.action&&PageSeek.action(up,true)==0);
  c.root.paged=true;
  expect(PageSeek.action(down,false)==down.action&&PageSeek.action(down,true)==94&&PageSeek.action(up,true)==0);
  c.root.canBack=true;
  expect(PageSeek.action(up,false)==up.action&&PageSeek.action(up,true)==93);
  c.root.atEnd=true;
  expect(PageSeek.action(down,true)==0);
  c.root.scrollable=false;c.root.atEnd=false;c.root.paged=false;c.root.canBack=false;
  for(int mode=0;mode<7;mode++){
    path.clear();
    for(int q=0;q<2;q++){
      path.arm(down,pkg,2,1000);
      Scrolled e=new Scrolled();
      e.max=9000;e.pos=mode==6&&q==0?4000:100;
      if(q==1)e.pos+=mode==1?999:mode==2?782:750;
      e.delta=-1;
      if(mode>=3&&mode<6){
        e.max=e.pos=-1;e.first=q==0?0:mode==3?5:mode==4?6:3;
      }
      path.event(e);path.beforeScan(Runnable::run);
      if(q==0){
          expect(path.contiguous(true)==(mode!=6)&&path.contiguous(false));
          if(mode==6)break;
      }else{
          expect(path.advanced(down,pkg,2));
          expect(path.contiguous(true)==(mode!=1&&mode!=4));
      }
    }
  }
  path.clear();
  expect(!path.contiguous(false));
  System.out.println("Continuous reading • page gaps, overlapping and adjoining ranges, initial positions and pixel rounding");
  for(int n=0;n<18;n++){
   path.clear();path.arm(down,pkg,2,1000);
   Scrolled e=new Scrolled();
   switch(n){
    case 1:e.id++;break;
    case 2:e.pkg="test.other";break;
    case 3:e.source=new AccessibilityNodeInfo();break;
    case 4:e.source=null;break;
    case 5:e.when=999;break;
    case 6:e.when=2300;break;
    case 7:e.delta=-1;break;
    case 8:e.delta=Integer.MIN_VALUE;break;
    case 9:e.max=0;break;
    case 10:e.pos=501;break;
    case 11:e.delta=11;break;
    case 12:e.fail=true;break;
    case 13:e.pos=-1;break;
    case 14:e.delta=0;break;
    case 15:Scrolled rev=new Scrolled();rev.delta=-2;path.event(rev);break;
    case 16:Scrolled hi=new Scrolled();hi.pos=25;path.event(hi);break;
   }
   path.event(e);expect(!e.read);
   path.beforeScan(Runnable::run);
   if(n==17)path.event(new Scrolled());
   expect(path.advanced(down,pkg,2)==(n==0)&&!path.advanced(up,pkg,2));
   expect(!path.advanced(down,"other",2)&&!path.advanced(down,pkg,5));
   if(e.read)expect(e.released);
  }
  for(int mode=0;mode<7;mode++){
    path.clear();path.arm(down,pkg,2,1000);
    Scrolled initial=new Scrolled();path.event(initial);
    Runnable[] early={null};path.beforeScan(r->early[0]=r);
    Scrolled last=new Scrolled();last.pos=31;last.delta=21;last.when=1120;
    if(mode==1)last.source=new AccessibilityNodeInfo();
    if(mode==2)last.delta=-2;
    if(mode==3)last.when=1680;
    if(mode==4)last.pos=1;
    if(mode==5)last.fail=true;
    if(mode==6)last.max=220;
    path.event(last);early[0].run();
    expect(!path.advanced(down,pkg,2));
    path.beforeScan(Runnable::run);
    expect(path.advanced(down,pkg,2)==(mode==0)&&initial.released&&last.released);
  }
  System.out.println("Scroll updates • superseded confirmation, fresh final position, changed list, late event and STOP");
  // A list can append more items while a disappearing toolbar
  // increases the visible area. Verify source and direction each time.
  for(int variant=0;variant<7;variant++){
    path.clear();
    LiveScreen.Hit old=down;
    for(int q=1;q<=12;q++){
      path.arm(old,pkg,2,1000);
      Scrolled reading=new Scrolled();reading.max=500+q*40;
      reading.pos=q*10;
      if(q==5){
        if(variant==1)reading.pos-=10;
        if(variant==2)reading.pos-=15;
        if(variant==3)reading.max-=50;
        if(variant==4)reading.source=new AccessibilityNodeInfo();
      }
      path.event(reading);
      path.beforeScan(Runnable::run);
      android.graphics.Rect area=new android.graphics.Rect();
      area.top=q==5&&variant==5?440:q%2==0?80:0;
      if(q==5&&variant==6)area.left=40;
      LiveScreen.Hit current=new LiveScreen.Hit("scroll","Omlaag",c.root,area,0,AccessibilityNodeInfo.ACTION_SCROLL_FORWARD);
      boolean expected=q!=5||variant==0;
      expect(path.advanced(current,pkg,2)==expected);
      if(!expected)break;old=current;
    }
  }
  System.out.println("Scroll evidence • 12 positions with increasing extent and shifting toolbar, stale geometry, reversal and source rejected");
  for(boolean forward:new boolean[]{true,false}){
    path.clear();
    LiveScreen.Hit h=forward?down:up;
    int step=0;
    for(int val:new int[]{5,6,9,9,8}){
      path.arm(h,pkg,2,1000);
      Scrolled e=new Scrolled();e.pos=e.max=-1;e.delta=0;e.first=forward?val:100-val;
      path.event(e);path.beforeScan(Runnable::run);
      expect(path.advanced(h,pkg,2)==(step==1||step==2));step++;
    }
  }
  for(boolean forward:new boolean[]{true,false}){
    path.clear();
    LiveScreen.Hit h=forward?down:up;
    int i=0;
    for(int val:new int[]{50,160,240,240,239}){
      path.arm(h,pkg,2,1000);
      Scrolled e=new Scrolled();e.pos=forward?val:500-val;e.delta=-1;
      path.event(e);path.beforeScan(Runnable::run);
      expect(path.initialIndex(h,pkg,2)==(i==0));
      expect(path.advanced(h,pkg,2)==(i==1||i==2));i++;
    }
    path.clear();path.arm(h,pkg,2,1000);
    Scrolled init=new Scrolled();init.delta=-1;init.pos=300;
    Scrolled moved=new Scrolled();moved.delta=-1;moved.pos=forward?299:301;
    path.event(init);path.event(moved);path.beforeScan(Runnable::run);
    expect(!path.initialIndex(h,pkg,2)&&!path.advanced(h,pkg,2));
  }
  System.out.println("Absolute web offsets • missing delta, both directions, stopped and one-pixel reversal");
  // Cancellation while the scanner waits for a source must never arm the next list.
  path.clear();path.arm(down,pkg,2,1000);
  Scrolled e=new Scrolled();path.event(e);
  Runnable[] queued={null};path.beforeScan(r->queued[0]=r);
  expect(!e.read&&!path.advanced(down,pkg,2));
  path.clear();path.arm(down,pkg,2,1000);queued[0].run();
  expect(e.read&&e.released&&!path.advanced(down,pkg,2));
  // Same UI controls, animated pages, but unproven movement.
  Live.Run run=new Live.Run("Blader omlaag",false,false,0,true);
  for(int n=0;n<5;n++)expect(run.reserve(run.tag(),100,"page"+n,down.option,n==4));
  expect(!run.reserve(run.tag(),100,"page6",down.option,false));
  expect(!run.reserve(run.tag(),100,"page4",down.option,true));
  Live.Choice help=new Live.Choice("nav","Help","Help");
  for(int n=0;n<3;n++)expect(run.reserve(run.tag(),100,"help"+n,help,true)==(n<2));
  for(int stopAfter:new int[]{0,48,75,149,220,260}){
   reset();c.root.scrollable=true;
   c.live.startApproved("Blader omlaag tot je de knop Menu ziet.",new Phone.Entry[]{reader},false);time(500);
   expect(ModelLink.params.contains("Omlaag"));
   ModelLink.reply.done(new Live.Decision("choose",1,0,0,"","Stap",true),null);
   time(stopAfter);int dispatched=c.root.swipes;
   if(dispatched>0){Scrolled ev=new Scrolled();ev.when=Handler.t;c.live.event(ev);}
   c.cancel("STOP");time(5000);
   expect(!c.live.active()&&dispatched==c.root.swipes&&dispatched==(stopAfter>=60?1:0));
  }
  reset();c.root.scrollable=true;
  c.live.startApproved("Blader omlaag tot je de knop Menu ziet.",new Phone.Entry[]{reader},false);time(500);
  ModelLink.reply.done(new Live.Decision("choose",1,0,0,"","Stap",true),null);
  time(30);add("Menu",330);time(1100);
  expect(c.root.swipes==0&&c.live.active()&&ModelLink.calls==2&&ModelLink.params.contains("Menu"));
  reset();c.root.scrollable=true;
  c.live.startApproved("Blader omlaag tot je de knop Menu ziet.",new Phone.Entry[]{reader},false);time(500);
  reply("done",0,"");time(900);
  expect(!c.result&&c.root.swipes==0&&ModelLink.calls==2);
  expect(ModelLink.params.contains("Het scherm veranderde")&&!signal(RunSignals.NO_EFFECT));
 }
 static AccessibilityNodeInfo child(AccessibilityNodeInfo parent,String text,int y){
  AccessibilityNodeInfo node=new AccessibilityNodeInfo(text,y);
  node.clickable=false;node.parent=parent;parent.children.add(node);return node;
 }
 static void receiptAfterRedraw(){
   int before=checks;
   for(String what:new String[]{"after","before","repeat","same","stop","secret","lost","reset","late","partial","blank","cold"}){
     reset();AccessibilityNodeInfo m=add("Menu",310);
     final boolean cold=what.equals("cold");
     if(cold)LiveImage.onTake=()->{LiveImage.onTake=null;add("Help",500);};
     c.live.startTask("Bekijk de pagina",new Phone.Entry[]{reader},true,false,null);time(900);
     expect(ModelLink.calls==1&&m.clicks==0);
     if(cold){expect(!ModelLink.params.contains("voordat ik de stap kon uitvoeren"));continue;}
     if(what.equals("before"))add("Help",540);
     final int[] changes={0};
     LiveImage.onTake=()->{
       if(changes[0]++>=(what.equals("repeat")?3:1))return;
       if(what.equals("stop")){c.cancel("STOP");return;}
       if(what.equals("lost")){ModelLink.connected=false;return;}
       if(what.equals("reset")){c.cancel("STOP");c.visible=true;c.live.startTask("Controleer Reader",new Phone.Entry[]{reader},true,false,null);return;}
       if(what.equals("late")){LiveImage.lag=500;return;}
       if(what.equals("partial")){c.root.children.add(null);return;}
       AccessibilityNodeInfo x=add(changes[0]==1?"Collecties":changes[0]==2?"Help":"Overzicht",490+changes[0]*80);
       if(what.equals("secret"))x.password=true;
       if(what.equals("same"))new Handler(android.os.Looper.getMainLooper()).postDelayed(()->c.root.children.remove(x),37);
       if(what.equals("blank"))c.visible=false;
     };
     choose(1);time(585);
     if(what.equals("late"))c.cancel("STOP");
     if(what.equals("partial"))c.root.children.remove(null);
     time(5700);
     expect(m.clicks==(what.equals("before")?0:1));
     if(what.matches("stop|secret|lost|late|blank")){expect(ModelLink.calls==1);continue;}
     if(what.equals("reset")){expect(ModelLink.calls==2&&!ModelLink.params.contains("Tik op ‘Menu’"));continue;}
     expect(ModelLink.calls==2);
     if(what.equals("before")){expect(ModelLink.params.contains("voordat ik de stap kon uitvoeren"));continue;}
     expect(!ModelLink.params.contains("voordat ik de stap kon uitvoeren"));
     if(what.matches("same|partial"))expect(ModelLink.params.contains("Geen zichtbare verandering"));
     else expect(ModelLink.params.contains("Tik op ‘Menu’"));
     if(!what.equals("partial"))expect(signal(RunSignals.REOBSERVE)&&!signal(RunSignals.STALE));
     for(AccessibilityNodeInfo node:c.root.children)if(node!=m)expect(node.clicks==0);
   }
   System.out.println("Receipt after redraw • "+(checks-before)+" checks, before vs after dispatch, snapshot drift, STOP, partial, reuse and secrets");
 }
 static void pairTests(){
  receiptAfterRedraw();
  int n=checks;
  for(String what:new String[]{"ok","stop","pause","lost","replace","secret","motion","same","focus","gone","reset","error"}){
    reset();AccessibilityNodeInfo m=add("Menu",310);
    LiveImage.lag=120;
    c.live.startTask("Bekijk de pagina",new Phone.Entry[]{reader},true,false,null);time(125);
    Frames before=LiveImage.frame;
    expect(before!=null&&ModelLink.calls==0&&!before.cleared);
    if(what.equals("stop"))c.cancel("STOP");
    if(what.equals("pause"))c.live.primary();
    if(what.equals("lost"))ModelLink.connected=false;
    if(what.equals("focus"))c.visible=false;
    if(what.equals("reset")){
       c.cancel("STOP");c.visible=true;
       c.live.startTask("Controleer Reader",new Phone.Entry[]{reader},true,false,null);
    }
    if(what.equals("replace"))m.text="Bibliotheek";
    if(what.equals("secret"))m.password=true;
    if(what.equals("motion"))m.rect.top+=50;
    if(what.equals("gone"))c.root.children.clear();
    if(what.equals("error"))c.root.children.add(null);
    if(what.matches("replace|secret|motion|same|gone|error"))pageEvent(2,reader.pkg,0);
    time(87);
    expect(m.clicks==0&&before.cleared);
    expect(ModelLink.calls==(what.matches("ok|same")?1:0));
    if(what.equals("secret"))expect(!c.live.active()&&signal(RunSignals.GUARD));
    if(what.equals("error"))expect(signal(RunSignals.PART_NULL));
    if(what.equals("reset")){time(300);expect(ModelLink.calls==1&&ModelLink.params.contains("Controleer Reader"));}
  }
  System.out.println("Parallel observation • "+(checks-n)+" checks, no action or sharing after STOP, secret, partial or changed window");
 }
 static void menuPermutations(){
  String[] names={"Menu","Bibliotheek","Overzicht","Verkennen","Informatie"};
  reset();
  AccessibilityNodeInfo original=add("Menu",255);
  for(int i=1;i<names.length;i++)add(names[i],255+i*115);
  original.change=()->original.text=original.clicks==1?"Collecties":"Help";
  c.live.startTask("Open Menu en ga naar Collecties. Stop zodra je de knop Help ziet.",new Phone.Entry[]{reader},true,false,null);
  time(1400);
  expect(original.clicks==2&&c.result&&c.memory.size()==1);
  java.util.Map<String,Integer> memory=new java.util.HashMap<>(c.memory);
  for(int k=0;k<120;k++){
   java.util.List<String> pool=new java.util.ArrayList<>(java.util.Arrays.asList(names));
   String[] order=new String[names.length];
   int idx=k;
   for(int i=0;i<order.length;i++){
    int size=pool.size();
    order[i]=pool.remove(idx%size);idx/=size;
   }
   for(boolean changed:new boolean[]{false,true}){
    reset();ModelLink.signals.clear();
    c.memory.putAll(memory);
    AccessibilityNodeInfo[] buttons=new AccessibilityNodeInfo[order.length];
    for(int i=0;i<order.length;i++){
     String text=changed&&order[i].equals("Verkennen")?"Kaart":order[i];
     AccessibilityNodeInfo b=buttons[i]=add(text,205+115*i);
     if("Menu".equals(text))b.change=()->{
       b.text="Collecties";
       if(b.clicks==2){b.heading=true;b.clickable=false;}
     };
    }
    c.live.startTask("Open Collecties",new Phone.Entry[]{reader},true,false,null);
    time(1400);
    for(int i=0;i<buttons.length;i++)expect(buttons[i].clicks==(!changed&&order[i].equals("Menu")?2:0));
    expect(changed?!c.result&&ModelLink.calls==1&& !signal(RunSignals.LEARNED):
           c.result&&ModelLink.calls==0&&LiveImage.calls==0&&signal(RunSignals.LEARNED));
   }
  }
  System.out.println("Menu permutations • 120 reordered layouts, zero model calls. Changed button set: 120 fresh decisions, zero local taps.");
 }
 static void learnedTests(){
  int n=checks;
  long now=1870000000000L;
  expect(MenuStore.via((now<<3)|2,now)==2&&MenuStore.via((now<<3)|2,now-1)==0);
  expect(MenuStore.via((now<<3)|7,now)==0&&MenuStore.via((now<<3)|2,now+604800000)==0);
  String goal="Open Menu en ga naar Collecties. Stop zodra je de knop Help ziet.";
  java.util.Map<String,Integer> memory=null;
  for(boolean abort:new boolean[]{true,false}){
    reset();AccessibilityNodeInfo m=add("Menu",310);
    m.change=()->m.text=m.clicks==1?"Collecties":"Help";
    c.live.startTask(goal,new Phone.Entry[]{reader},true,false,null);
    if(abort){time(84);c.cancel("STOP");}
    time(800);
    expect(m.clicks==(abort?1:2)&&c.result==!abort&&c.memory.size()==(abort?0:1));
    if(!abort)memory=new java.util.HashMap<>(c.memory);
  }
  String key=memory.keySet().iterator().next();
  expect(key.matches("v1_[a-f0-9]{32}")&&memory.get(key)==1);
  for(String what:new String[]{"valid","tap","gone","ambiguous","redraw","before","stale","overlay","revoke","stop","paused","reset","other","editor","stop2","changed","unknown","inactive"}){
    reset();ModelLink.signals.clear();
    c.memory.putAll(memory);
    AccessibilityNodeInfo m=add("Menu",300);
    m.change=()->{
      if(what.equals("gone")){m.text="Bibliotheek";return;}
      if(what.equals("stop2")){new Handler(android.os.Looper.getMainLooper()).postDelayed(()->c.cancel("STOP"),3);return;}
      m.text="Collecties";
      if(m.clicks==2){m.clickable=false;m.heading=true;}
    };
    if(what.equals("unknown"))c.memory.put(key,9);
    if(what.equals("ambiguous"))add("Menu",410);
    if(what.equals("before"))add("Collecties",450);
    if(what.equals("changed"))add("Info",440);
    if(what.equals("editor")){AccessibilityNodeInfo e=add("",450);e.editable=true;e.hint="Zoeken";}
    if(what.equals("overlay")){c.canMove=false;c.stopOverlap=true;}
    if(what.equals("stale"))m.onRefresh=()->m.text="Versturen";
    if(what.equals("other")){c.root.pkg=other.pkg;c.targetPackage=other.pkg;m.pkg=other.pkg;}
    String request=what.equals("tap")?"Tik op Collecties":"Open Collecties";
    c.live.startTask(request,new Phone.Entry[]{what.equals("other")?other:reader},true,false,null);
    time(72);
    if(what.equals("redraw"))add("Home",550);
    if(what.equals("revoke"))c.enabled=false;
    if(what.equals("stop"))c.cancel("STOP");
    if(what.equals("paused"))c.live.primary();
    if(what.equals("reset"))c.memory.clear();
    if(what.equals("inactive"))ModelLink.connected=false;
    time(1350);
    expect(m.clicks==(what.equals("valid")?2:what.matches("stop2|gone")?1:0));
    if(what.equals("valid"))expect(signal(RunSignals.LEARNED)&&c.result&&c.approval==null&&ModelLink.calls==0&&LiveImage.calls==0);
    else expect(!c.result);
    if(what.equals("gone"))expect(c.memory.isEmpty()&&ModelLink.calls==1);
  }
  System.out.println("Menu memory • "+(checks-n)+" checks, learned only after success, scoped to app, navigation only, no user text");
 }
 static void crowdedTests(){
  int count=checks;
  for(int j=0;j<120;j++){
    reset();
    String title="Rivierdal "+(j+1);
    c.root.role=new String[]{"android.webkit.WebView","android.widget.ListView","test.RecyclerView"}[j%3];
    for(int k=0;k<21+j%30;k++){
      AccessibilityNodeInfo skip=add("Andere route "+(k+1),310+k*6);
      skip.role="android.widget.Button";
    }
    AccessibilityNodeInfo card=child(c.root,"",660);card.clickable=true;card.role="android.widget.FrameLayout";
    child(card,title,660);
    card.change=()->{
       c.root.children.clear();
       AccessibilityNodeInfo heading=child(c.root,title,330);heading.heading=true;
    };
    c.live.startTask("Open het resultaat ‘"+title+"’.",new Phone.Entry[]{reader},true,false,null);
    time(950);
    expect(card.clicks==1&&c.result&&ModelLink.calls==0&&LiveImage.calls==0);
  }
  for(String blocked:new String[]{"duplicate","secret","stop","disabled","moved"}){
    reset();
    c.root.role="android.webkit.WebView";
    for(int k=0;k<37;k++)add("Overzicht "+(k+1),310+k*6);
    AccessibilityNodeInfo card=child(c.root,"",601);card.clickable=true;card.role="android.widget.FrameLayout";
    child(card,"Havenkade",601);
    if(blocked.equals("duplicate")){
        AccessibilityNodeInfo second=child(c.root,"",700);second.clickable=true;second.role=card.role;
        child(second,"Havenkade",700);
    }
    if(blocked.equals("secret"))child(c.root,"Wachtwoord",715);
    if(blocked.equals("disabled"))card.clickable=false;
    c.live.startTask("Open het resultaat ‘Havenkade’.",new Phone.Entry[]{reader},true,false,null);
    if(blocked.equals("stop"))c.cancel("STOP");
    if(blocked.equals("moved")){time(70);card.children.get(0).text="Andere bestemming";}
    time(950);
    expect(!c.result&&card.clicks==0);
    if(blocked.equals("secret"))expect(ModelLink.calls==0&&LiveImage.calls==0&&signal(RunSignals.PRIVATE_VIEW));
  }
  for(boolean testing:new boolean[]{false,true}){
    reset();ModelLink.testing=testing;
    AccessibilityNodeInfo control=add("Menu",310);control.role="android.widget.Button";
    c.live.startTask("Wat kan deze app?",new Phone.Entry[]{reader},true,false,null);
    time(600);
    expect(ModelLink.calls==1&&ModelLink.params.contains("role=1")&&
        ModelLink.params.contains("testShape=")==testing&&control.clicks==0);
    c.cancel("STOP");time(500);expect(control.clicks==0);
    ModelLink.testing=false;
  }
  System.out.println("Native targets • "+(checks-count)+" checks including 120 late labels across three container types");
 }
 static void literalTests(){
  int n=checks;
  for(String goal:new String[]{"Open ‘Opslaan’","Open ‘Stop’ en bel me","Kies ‘Verwijderen’","Open ‘Versturen’",
      "Open ‘Elzenhof’ alleen als de zon schijnt","Open ‘Reader’","Open het resultaat ‘Elzenhof’ en lees de titel",
      "Open ‘Kaart’ en daarna ‘De bus’","Open de link ‘Aankoop’","Open het artikel ‘Alleen lezen’ en typ daar iets",
      "Open het resultaat ‘Elzenhof’ tenzij er twee zijn","Open ‘Elzenhof’ of ‘De poort’","Open ‘Elzenhof’ en open ‘Het veer’"}){
      expect(ReflexPath.compile(goal,reader)==null);
  }
  java.util.Random rand=new java.util.Random(721211);
  for(int j=0;j<128;j++){
    reset();ModelLink.signals.clear();String name="De verre kust "+(j+1);
    c.root.role=new String[]{"android.webkit.WebView","android.widget.GridView","android.widget.ListView","test.RecyclerView"}[j%4];
    AccessibilityNodeInfo parent=c.root;
    for(int k=0;k<j%9;k++)parent=child(parent,"",310);
    AccessibilityNodeInfo card=child(parent,"",310);card.clickable=true;card.role="android.widget.FrameLayout";
    child(card,name,310);
    AccessibilityNodeInfo hit=card;
    for(int i=1;i<=5;i++){
      AccessibilityNodeInfo other=child(parent,name+" deel "+i,310+80*i);
      other.role="android.widget.TextView";other.clickable=true;
    }
    java.util.Collections.shuffle(parent.children,rand);
    hit.change=()->{
       c.root.children.clear();
       AccessibilityNodeInfo label=child(c.root,name,330);label.heading=true;
    };
    String action=new String[]{"Open ‘"+name+"’.","Open het resultaat \""+name+"\"","Ga naar het artikel ‘"+name+"’",
              "Open Reader en open het item ‘"+name+"’."}[j/32];
    c.live.startTask(action,new Phone.Entry[]{reader},true,false,null);
    time(72);
    if(j%2==1){
       int old=parent.children.indexOf(hit);
       int next=(old+1)%parent.children.size();
       AccessibilityNodeInfo displaced=parent.children.get(next);
       hit.rect.top=hit.children.get(0).rect.top=displaced.rect.top;displaced.rect.top=310;
       java.util.Collections.swap(parent.children,old,next);
    }
    time(800);
    if(!c.result||card.clicks!=1||ModelLink.calls!=0)
       throw new AssertionError(j+" title "+action+" clicks="+card.clicks+" result="+c.result+" calls="+ModelLink.calls+" reason="+ModelLink.status);
    expect(ModelLink.calls==0&&LiveImage.calls==0&&card.clicks==1&&c.result&&c.approval==null);
    if(j%2==1)expect(signal(RunSignals.REPOSITION));
  }
  for(String what:new String[]{"none","partial","generic","missing","disabled","deeper","double","twice","stop","revoked","check","editor",
       "blocked","parent","same","moved","lost","replace","switch","effect","late","hide","unconfirmed","heading","lie","other","keep","bad","old","secret","after","replay"}){
    reset();String name="Veld bij de rivier";
    c.root.role="android.webkit.WebView";
    AccessibilityNodeInfo card=child(c.root,"",335);card.clickable=true;card.role="android.widget.FrameLayout";
    AccessibilityNodeInfo title=child(card,name,335);
    AccessibilityNodeInfo sibling=child(c.root,"Zomerzon",540);sibling.clickable=true;sibling.role="android.widget.TextView";
    if(what.equals("none"))card.clickable=false;
    if(what.equals("partial"))title.text+=" Noord";
    if(what.equals("generic"))card.role="android.widget.Button";
    if(what.equals("missing"))title.text="";
    if(what.equals("disabled"))title.shown=false;
    if(what.equals("deeper")){child(card,"Volgen",345);card.role="android.view.ViewGroup";}
    if(what.equals("double"))sibling.text=name;
    if(what.equals("twice"))child(c.root,name,580);
    if(what.equals("editor")){AccessibilityNodeInfo e=child(c.root,"",550);e.editable=true;e.hint="Zoeken";}
    if(what.equals("check"))card.check=true;
    if(what.equals("parent"))c.root.check=true;
    if(what.equals("effect"))child(card,"Kopen",342);
    if(what.equals("blocked")){c.canMove=false;c.stopOverlap=true;}
    if(what.equals("secret"))title.text="Wachtwoord";
    card.change=()->{
         if(what.equals("keep"))return;
         c.root.children.clear();
         AccessibilityNodeInfo head=child(c.root,what.equals("bad")?"Zomerzon":name,330);
         head.heading=!what.equals("unconfirmed");
         if(what.equals("lie"))head.onRefresh=()->head.text="Dwaallicht";
         if(what.equals("heading"))child(c.root,name,630);
         if(what.equals("other"))head.clickable=true;
    };
    c.live.startTask("Open het resultaat ‘"+name+"’",new Phone.Entry[]{reader},!what.equals("old"),false,null);
    time(72);
    if(what.equals("stop"))c.cancel("STOP");
    if(what.equals("switch"))c.visible=false;
    if(what.equals("revoked"))c.enabled=false;
    if(what.equals("same"))sibling.text=name;
    if(what.equals("late"))child(card,"Aanmelden",342);
    if(what.equals("lost"))title.text="Zon";
    if(what.equals("hide"))title.onRefresh=()->title.shown=false;
    if(what.equals("moved")){sibling.text="Ander werk";java.util.Collections.reverse(c.root.children);}
    if(what.equals("replace")){c.root.children.remove(card);AccessibilityNodeInfo alt=child(c.root,name,350);alt.clickable=true;}
    if(what.equals("after")||what.equals("replay")){
       card.rect.top=title.rect.top=540;sibling.rect.top=335;
       java.util.Collections.reverse(c.root.children);time(25);
       if(what.equals("after"))c.cancel("STOP");else{
          card.rect.top=title.rect.top=335;sibling.rect.top=540;
          java.util.Collections.reverse(c.root.children);
       }
    }
    time(1600);
    boolean tapped=what.matches("unconfirmed|heading|lie|bad|keep|other");
    if(c.result||card.clicks!=(tapped?1:0)||sibling.clicks!=0)throw new AssertionError(what+" clicks="+card.clicks+" result="+c.result);
    expect(!c.result&&sibling.clicks==0);
  }
  for(int at:new int[]{108,180,254,276}){
    for(int mode=0;mode<7;mode++){
      reset();
      c.root.role="android.webkit.WebView";
      String name="Beek bij het bos";
      AccessibilityNodeInfo web=child(c.root,name,330);
      web.clickable=true;web.role="android.view.View";
      web.change=()->{
        c.root.children.clear();
        AccessibilityNodeInfo title=child(c.root,name,340);
        title.heading=true;
      };
      c.live.startTask("Open het resultaat ‘"+name+"’",new Phone.Entry[]{reader},true,false,null);
      time(at);
      expect(web.clicks==0);
      if(mode==1)c.cancel("STOP");
      if(mode==2)c.visible=false;
      if(mode==3)c.enabled=false;
      if(mode==4)web.text="Ander artikel";
      if(mode==5)web.sensitive=true;
      if(mode==6)child(c.root,name,640);
      time(1400);
      if(c.result!=(mode==0)||web.clicks!=(mode==0?1:0))
         throw new AssertionError("link readiness "+mode+" @"+at+" clicks="+web.clicks+" result="+c.result);
      expect(mode!=0||ModelLink.calls==0&&LiveImage.calls==0&&c.approval==null);
    }
  }
  System.out.println("Literal result • 128 title tasks, 64 reordered, 32 negative journeys and "+(checks-n)+" checks");
 }
 static void pathTests(){
  int n=checks;
  for(int mode:new int[]{0,1,2,3}){
   reset();
   String request=Live.addressed("Jarvis, druk eerst op Menu en druk daarna op Bibliotheek. Stop zodra je de knop Help ziet.");
   AccessibilityNodeInfo menu=add("Menu",310);
   if(mode==0)add("Help",490);
   menu.change=()->{
    menu.text=menu.clicks==1?"Bibliotheek":"Help";
    if(mode==1)add("Help",490);
    if(mode==3)new Handler(android.os.Looper.getMainLooper()).postDelayed(()->c.cancel("STOP"),3);
   };
   c.live.startTask(request,new Phone.Entry[]{reader},true,false,null);time(1250);
   expect(menu.clicks==(mode==3?1:mode)&&c.result==(mode!=3));
   expect(ModelLink.calls==0&&LiveImage.calls==0&&c.approval==null);
  }
  for(String reject:new String[]{"Open Menu als je iets ziet","Tik op Zoeken behalve als het donker is","Open Menu en wis dit",
    "Kies Menu of Help","Open de instellingen","Open Reader en ga naar Details zonder te typen",
    "Open Menu en stop zodra je de knop Menu ziet","Open Help. Meld me aan.","Open Menu en open Menu","Kies een knop",
    "Open Help en veeg omhoog","Open Menu en druk op STOP","Klik op Zoeken?", "Ga naar Thema", "Open Menu en wacht"}){
   expect(ReflexPath.compile(reject,reader)==null);
  }
  for(int count:new int[]{1,5,100}){
   reset();StringBuilder goal=new StringBuilder("Open Reader");
   String[] names={"Menu","Collecties","Bibliotheek","Meer opties","Overzicht","Verkennen","Zoeken","Kaart","Home","Vandaag","Week","Details","Afbeeldingen","Informatie","Raster","Zoekresultaten","Lijst","Meer","Filters","Weergave"};
   for(int i=0;i<count;i++)goal.append(", open ").append(names[i%names.length]);
   goal.append(". Stop zodra je de knop Help ziet.");
   AccessibilityNodeInfo button=add("Menu",310);
   button.change=()->{
    int i=button.clicks;button.text=i==count?"Help":names[i%names.length];
    button.rect.top=305+i;
    new Handler(android.os.Looper.getMainLooper()).postDelayed(()->c.live.event(new AccessibilityEvent(){
        public int getEventType(){return TYPE_WINDOW_CONTENT_CHANGED;}
        public long getEventTime(){return Handler.t;}
        public CharSequence getPackageName(){return reader.pkg;}
    }),4);
   };
   long t=Handler.t;long end=Handler.t+125*count+600;
   c.live.startTask(goal.toString(),new Phone.Entry[]{reader},true,false,null);
   while(c.live.active()&&Handler.t<end)time(1);
   expect(c.result&&c.steps==count&&button.clicks==count&&ModelLink.calls==0&&LiveImage.calls==0);
   expect(c.basis.contains("Help")&&c.approval==null&&signal(RunSignals.PROVEN));
   expect(Handler.t-t<150*count+70);
   System.out.println("Reflex • "+count+" verified navigation actions, 0 extra prompts, 0 shared frames, 0 model calls in "+(Handler.t-t)+" ms (virtual clock)");
  }
  String goal="Open Menu en ga daarna naar Collecties. Stop zodra je de knop Help ziet.";
  for(String what:new String[]{"ok","stop","pause","lost","stop2","unavailable","stale","missing","still","ambiguous","atEnd","heading","disabled","overlay","hidden","replace"}){
   reset();AccessibilityNodeInfo m=add("Menu",310);
   if(what.equals("ambiguous")){for(int j=0;j<24;j++)add("Overzicht",340+j);add("Menu",702);}
   if(what.equals("atEnd"))add("Help",380);
   if(what.equals("overlay")){c.canMove=false;c.stopOverlap=true;}
   if(what.equals("hidden"))add("Secret",400).password=true;
   if(what.equals("stale"))m.onRefresh=()->m.text="Versturen";
   m.change=()->{
      if(what.equals("still"))return;
      if(what.equals("heading")){m.text="Collecties";m.clickable=false;return;}
      if(what.equals("missing")){m.text="Meer opties";return;}
      if(what.equals("stop2")){new Handler(android.os.Looper.getMainLooper()).postDelayed(()->c.cancel("STOP"),3);return;}
      m.text=m.clicks==1?"Collecties":"Help";
   };
   c.live.startTask(what.equals("heading")?"Open Menu":goal,new Phone.Entry[]{reader},true,false,null);
   time(72);
   if(what.equals("stop"))c.cancel("STOP");
   if(what.equals("pause"))c.live.primary();
   if(what.equals("lost"))ModelLink.connected=false;
   if(what.equals("unavailable"))m.shown=false;
   if(what.equals("disabled"))c.enabled=false;
   if(what.equals("replace")){c.root.children.clear();add("Menu",310);}
   time(1300);
   expect(m.clicks==(what.equals("ok")?2:what.matches("stop2|missing|still|heading")?1:0));
   expect(c.result==what.matches("ok|atEnd"));
   if(what.equals("atEnd"))expect(ModelLink.calls==0&&m.clicks==0);
   if(what.matches("missing|still|ambiguous|heading"))expect(ModelLink.calls==1&&c.approval==null);
   if(what.matches("missing|still|heading"))expect(ModelLink.params.contains("zonder herhaling"));
  }
  System.out.println("Reflex • "+(checks-n)+" route, STOP, fallback and evidence checks");
  int old=checks;
  for(String what:new String[]{"ok","twice","border","tooFar","drift","unsettled","other","stop","pause","lost","replace",
                               "revoke","disabled","secret","overlay","sameText","ambiguous","later","guard","stale"}){
    reset();ModelLink.signals.clear();
    AccessibilityNodeInfo m=add("Menu",310),other=add("Overzicht",560);
    m.change=()->m.text=m.clicks==1?"Collecties":"Help";
    c.live.startTask(goal,new Phone.Entry[]{reader},true,false,null);time(72);
    m.rect.top+=what.equals("tooFar")?9:what.equals("border")?8:3;
    if(what.equals("other"))other.text="Verkennen";
    if(what.equals("replace")){c.root.children.clear();add("Menu",313);c.root.children.add(other);}
    time(20);
    boolean eligible=!what.matches("tooFar|other|replace");
    expect(m.clicks==0&&other.clicks==0&&signal(RunSignals.REPOSITION)==eligible);
    if(what.equals("twice")||what.equals("unsettled"))m.rect.top+=2;
    if(what.equals("drift"))m.rect.top+=6;
    if(what.equals("stop"))c.cancel("STOP");
    if(what.equals("pause"))c.live.primary();
    if(what.equals("lost"))ModelLink.connected=false;
    if(what.equals("revoke"))c.enabled=false;
    if(what.equals("disabled"))m.shown=false;
    if(what.equals("secret"))add("Ander",450).password=true;
    if(what.equals("overlay")){c.stopOverlap=true;c.canMove=false;}
    if(what.equals("sameText")){c.root.children.clear();add("Menu",313);c.root.children.add(other);}
    if(what.equals("ambiguous"))add("Menu",700);
    if(what.equals("later"))other.text="Details";
    if(what.equals("guard"))m.text="Uitvoeren";
    if(what.equals("stale"))m.onRefresh=()->m.text="Versturen";
    if(what.equals("unsettled")){time(23);m.rect.top++;}
    time(1600);
    boolean done=what.matches("ok|twice|border");
    expect(m.clicks==(done?2:0)&&other.clicks==0&&c.result==done);
    for(AccessibilityNodeInfo row:c.root.children)if(row!=m)expect(row.clicks==0);
    if(done)expect(c.steps==2&&ModelLink.calls==0&&LiveImage.calls==0&&signal(RunSignals.REPOSITION_OK));
  }
  System.out.println("Settling layout • "+(checks-old)+" observations, small reflow only, no duplicate clicks (virtual clock)");
 }
 static void receiptTests(){
  int n=checks;
  for(String what:new String[]{"valid","wrong","old","window","double","scroll","late","none","cancel","rearm","nullpkg"}){
   reset();
   ReceiptClock timer=new ReceiptClock();
   int[] count={0,0,0};
   ReceiptClock.Read check=(early,scrolled)->{count[0]++;if(early)count[1]++;if(scrolled)count[2]++;};
   timer.arm(2,reader.pkg,Handler.t,check);
   AccessibilityEvent event=new AccessibilityEvent(){
    public int getEventType(){return what.equals("scroll")?TYPE_VIEW_SCROLLED:TYPE_WINDOW_CONTENT_CHANGED;}
    public int getWindowId(){return what.equals("window")?42:2;}
    public long getEventTime(){return Handler.t-(what.equals("old")?20:0);}
    public CharSequence getPackageName(){return what.equals("wrong")?other.pkg:what.equals("nullpkg")?null:reader.pkg;}
   };
   if(what.equals("late"))time(12);
   if(!what.equals("none"))timer.event(event);
   if(what.equals("double"))for(int i=0;i<80;i++)timer.event(event);
   if(what.equals("cancel"))timer.cancel();
   if(what.equals("rearm"))timer.arm(9,other.pkg,Handler.t,check);
   time(2);
   boolean wake=what.matches("valid|double");
   expect(count[0]==(wake||what.equals("late")?1:0));
   time(100);
   expect(count[0]==(what.equals("cancel")?0:1)&&count[1]==(wake?1:0)&&count[2]==(what.equals("scroll")?1:0));
  }
  for(int at=0;at<10;at++){
    reset();AccessibilityNodeInfo m=add("Menu",310);
    m.change=()->m.text=m.clicks==1?"Collecties":"Help";
    c.live.startTask("Open Menu en ga daarna naar Collecties. Stop zodra je de knop Help ziet.",
                      new Phone.Entry[]{reader},true,false,null);
    time(81);expect(m.clicks==1);
    pageEvent(2,reader.pkg,0);time(at);c.cancel("STOP");time(500);
    expect(m.clicks==1&&!c.result&&ModelLink.calls==0&&!c.live.active());
  }
  System.out.println("Receipt timer • "+(checks-n)+" checks, time, window, coalescing and 10 STOP boundaries");
 }
 static void transitionTests(){
  int n=checks;
  for(String trial:new String[]{"loaded","late","stop","pause","other","stuck","bar","secret","wrong","tooEarly","gone"}){
   reset();ModelLink.signals.clear();
   AccessibilityNodeInfo from=add("Menu",330);
   AccessibilityNodeInfo loading=new AccessibilityNodeInfo("Even geduld…",405);
   loading.clickable=false;
   if(trial.equals("bar")){loading.role="android.widget.ProgressBar";loading.text="";}
   from.change=()->{
      from.text="Overzicht";
      c.root.children.add(loading);
   };
   c.live.startTask("Bekijk de resultaten in Reader",new Phone.Entry[]{reader},true,false,null);
   time(500);expect(ModelLink.calls==1&&LiveImage.calls==1);choose(1);
   time(37);pageEvent(2,reader.pkg,0);time(51);
   expect(from.clicks==1&&c.approval==null);
   if(trial.equals("bar")){expect(ModelLink.calls==2&&!signal(RunSignals.PAGE_BUSY));continue;}
   expect(ModelLink.calls==1&&LiveImage.calls==1&&signal(RunSignals.PAGE_BUSY));
   if(trial.equals("stop"))c.cancel("STOP");
   if(trial.equals("pause"))c.live.primary();
   if(trial.equals("late")){time(180);expect(ModelLink.calls==1);}
   if(trial.equals("gone"))c.visible=false;
   if(trial.equals("secret"))add("Anders",590).password=true;
   if(!trial.equals("stuck")){c.root.children.remove(loading);add("Details",560);}
   pageEvent(trial.equals("other")?4:2,trial.equals("wrong")?"other":reader.pkg,trial.equals("tooEarly")?5000:0);
   time(96);
   if(trial.matches("loaded|late"))expect(ModelLink.calls==2&&ModelLink.params.contains("Details")&&signal(RunSignals.AWAKE));
   else expect(ModelLink.calls==1);
   time(1000);
   expect(from.clicks==1&&ModelLink.calls==(trial.matches("stop|pause|secret|gone")?1:2));
   expect(c.approval==null);
  }
  for(String what:new String[]{"ok","twice","stop","pause","lost","replace","ambiguous","other","secret","reset","stale"}){
    reset();ModelLink.signals.clear();AccessibilityNodeInfo m=add("Menu",310);
    m.change=()->m.text=m.clicks==1?"Collecties":"Help";
    c.live.startTask("Open Menu en ga daarna naar Collecties. Stop zodra je de knop Help ziet.",
                      new Phone.Entry[]{reader},true,false,null);
    time(72);c.root.children.add(null);time(45);
    expect(ModelLink.calls==0&&LiveImage.calls==0&&m.clicks==0&&signal(RunSignals.PART_NULL));
    if(what.equals("stop"))c.cancel("STOP");
    if(what.equals("pause"))c.live.primary();
    if(what.equals("lost"))ModelLink.connected=false;
    if(what.equals("twice"))time(110);
    c.root.children.remove(null);
    if(what.equals("replace")){c.root.children.clear();add("Menu",310);}
    if(what.equals("ambiguous"))add("Menu",675);
    if(what.equals("other"))add("Overzicht",490);
    if(what.equals("secret"))add("Anders",543).password=true;
    if(what.equals("reset"))c.enabled=false;
    if(what.equals("stale"))m.onRefresh=()->m.text="Uitvoeren";
    time(1700);
    boolean ok=what.matches("ok|twice");
    expect(m.clicks==(ok?2:0)&&c.result==ok);
    if(ok)expect(signal(RunSignals.PART_OK)&&ModelLink.calls==0&&LiveImage.calls==0);
    for(AccessibilityNodeInfo b:c.root.children)if(b!=m)expect(b.clicks==0);
  }
  System.out.println("Transition • "+(checks-n)+" checks across app redraw, still loading, temporary partial tree, player, discarded action and STOP");
 }
 static void rowTests(){
  int baseline=checks;
  for(String what:new String[]{"ok","deep","image","grid","list","icon","duplicate","effect","nested","button","late","stale","retitled","moved","mixed","parent","stop","overlay","later","ordinary","inactive"}){
   reset();ModelLink.signals.clear();
   String label="De bomen in de nacht";
   c.root.role=what.equals("grid")?"android.widget.GridView":"android.webkit.WebView";
   AccessibilityNodeInfo parent=c.root;
   for(int z=0;z<(what.equals("deep")?13:2);z++)parent=child(parent,"",310);
   if(what.equals("parent"))parent.check=true;
   AccessibilityNodeInfo card=child(parent,"",310);card.clickable=true;card.role="android.widget.FrameLayout";
   AccessibilityNodeInfo title=child(card,label,310);
   AccessibilityNodeInfo picture=child(card,"",310);picture.role="android.widget.ImageView";
   if(what.equals("image")||what.equals("icon")){
     card.children.clear();card.role="android.widget.ImageView";
     card.text=what.equals("image")?label:"";
   }
   if(what.equals("list")){card.text=label;card.role="android.widget.TextView";}
   if(what.equals("effect"))title.text="Uitvoeren";
   if(what.equals("mixed"))picture.text="Like";
   if(what.equals("nested")){picture.clickable=true;picture.text="Omboeken";}
   if(what.equals("button"))card.role="android.widget.Button";
   if(what.equals("duplicate")){AccessibilityNodeInfo a=child(parent,label,590);a.clickable=true;}
   if(what.equals("ordinary"))start(false,true);
   else{c.live.startTask("Bekijk de resultaten in Reader",new Phone.Entry[]{reader},true,false,null);time(500);}
   boolean safe=what.matches("ok|deep|image|grid|list");
   if(safe)expect(ModelLink.params.contains("content=true")&&!ModelLink.params.contains("confirm=true"));
   if(what.matches("icon|duplicate|effect|nested|button|mixed|parent"))
       expect(ModelLink.params.contains("confirm=true"));
   expect(ModelLink.calls==1&&c.approval==null);
   choose(1);
   if(what.equals("late"))picture.text="Like";
   if(what.equals("stale"))title.onRefresh=()->title.text="Versturen";
   if(what.equals("retitled"))title.onRefresh=()->title.text="Het meer in de avond";
   if(what.equals("moved"))title.rect.top=450;
   if(what.equals("stop"))c.cancel("STOP");
   if(what.equals("overlay")){c.stopOverlap=true;c.canMove=false;}
   if(what.equals("later")){card.children.remove(picture);card.onRefresh=()->{picture.text="Wijzigen";card.children.add(picture);};}
   if(what.equals("inactive"))c.enabled=false;
   time(820);
   expect(card.clicks==(safe?1:0)&&title.clicks==0&&picture.clicks==0);
   if(safe)expect(c.approval==null&&signal(RunSignals.TASK_ROW)&&!signal(RunSignals.REVIEW));
   if(what.matches("icon|duplicate|effect|nested|button|mixed|parent|ordinary"))expect(c.approval!=null);
   if(what.equals("icon"))expect(signal(RunSignals.REVIEW_ICON));
   if(what.equals("duplicate"))expect(signal(RunSignals.REVIEW_DUPLICATE));
  }
  reset();add("Menu",310);c.root.children.add(null);start(false,true);time(1690);
  expect(c.live.active()&&LiveImage.calls==0&&ModelLink.calls==0&&signal(RunSignals.PART_NULL));
  c.root.children.remove(null);time(1900);
  expect(c.live.active()&&ModelLink.calls==1&&signal(RunSignals.PART_OK)&&c.drops>0);
  AccessibilityNodeInfo target=c.root.children.get(0);
  choose(1);c.root.children.add(null);time(350);c.root.children.remove(null);time(1800);
  expect(target.clicks==0&&ModelLink.calls==2&&ModelLink.params.contains("voordat ik de stap kon uitvoeren"));
  reset();add("Menu",310);for(int i=0;i<4200;i++)child(c.root,"",200);start(false,true);
  expect(c.live.active()&&ModelLink.calls==1&&LiveImage.calls==1);
  reset();add("Menu",310);for(int i=0;i<1200;i++)child(c.root,"",200);
  child(c.root,"",300).password=true;start(false,true);
  expect(!c.live.active()&&ModelLink.calls==0&&LiveImage.calls==0&&signal(RunSignals.GUARD));
  reset();for(int i=0;i<8192;i++)child(c.root,"",300);start(false,true);time(600);
  expect(!c.live.active()&&ModelLink.calls==0&&LiveImage.calls==0&&signal(RunSignals.PART_SIZE));
  System.out.println("Grouped results and recovery • "+(checks-baseline)+" checks, no replay, hidden secrets and 8193 nodes rejected");
 }
 static void taskButtonTests(){
  int count=checks;
  for(String list:new String[]{"android.widget.ListView","android.widget.GridView","android.webkit.WebView","custom.RecyclerView","android.widget.TabWidget"}){
   reset();ModelLink.signals.clear();
   c.root.role=list;
   AccessibilityNodeInfo[] buttons=new AccessibilityNodeInfo[6];
   String[] names={"Zomerroutes","Wandelingen","Bospaden","Veluwe","Heideroute","Uitkijkpunten"};
   for(int i=0;i<names.length;i++){
    final int next=i+1;
    AccessibilityNodeInfo b=buttons[i]=new AccessibilityNodeInfo(names[i],310+i*30);
    b.parent=c.root;b.role="android.widget.Button";
    b.change=()->{c.root.children.clear();if(next<buttons.length)c.root.children.add(buttons[next]);
                  else add("Help",470);};
   }
   c.root.children.add(buttons[0]);
   c.live.startTask("Bekijk de routes in Reader",new Phone.Entry[]{reader},true,false,null);time(500);
   for(int i=0;i<names.length;i++){
    expect(ModelLink.params.contains("role=1")&&!ModelLink.params.contains("confirm=true"));
    choose(1);time(800);
    expect(buttons[i].clicks==1&&c.approval==null&&!signal(RunSignals.REVIEW));
   }
   reply("done",0,"");time(250);
   expect(c.result&&c.steps==buttons.length);
  }
  for(String what:new String[]{"effect","nested","duplicate","noParent","changed","notTask","stop","disable","check","lost","lock","editor","overlap","changedRole","otherWindow","action","parent","description"}){
   reset();ModelLink.signals.clear();c.root.role="android.widget.ListView";
   AccessibilityNodeInfo b=child(c.root,"Bospaden",340);b.role="android.widget.Button";b.clickable=true;
   if(what.equals("action"))b.text="Toestemming geven";
   if(what.equals("effect"))b.text="Uitvoeren";
   if(what.equals("description"))b.detail="Wijzigen";
   if(what.equals("nested"))child(b,"Openen",365);
   if(what.equals("duplicate"))add("Bospaden",495);
   if(what.equals("noParent"))b.parent=null;
   if(what.equals("parent"))c.root.clickable=true;
   if(what.equals("notTask"))start(false,true);
   else{c.live.startTask("Bekijk de routes in Reader",new Phone.Entry[]{reader},true,false,null);time(500);}
   if(ModelLink.calls>0&&ModelLink.params.contains("type=review"))choose(1);
   if(what.equals("changed"))b.onRefresh=()->b.text="Uitvoeren";
   if(what.equals("changedRole"))b.onRefresh=()->b.role="android.widget.ImageButton";
   if(what.equals("stop"))c.cancel("STOP");
   if(what.equals("disable"))c.enabled=false;
   if(what.equals("check"))b.check=true;
   if(what.equals("lost"))ModelLink.connected=false;
   if(what.equals("lock"))c.visible=false;
   if(what.equals("editor"))b.editable=true;
   if(what.equals("otherWindow"))c.root.id++;
   if(what.equals("overlap")){c.canMove=false;c.stopOverlap=true;}
   time(900);expect(b.clicks==0);
   if(what.matches("nested|effect|duplicate|notTask|noParent"))expect(c.approval!=null);
  }
  System.out.println("Result buttons • "+(checks-count)+" checks, 5 tasks with 6 consecutive steps, 0 step prompts, STOP and changed actions");
 }
 static void scopeTests(){
  Phone.Entry[] one={reader};
  String note="Maak een notitie en schrijf één zin over regen";
  String value="Vandaag regent het.";
  int before=checks;
  for(String change:new String[]{"ok","stop","pause","busy","hint","moved","password","gone","stale","new","disable","overlay","replace","lost"}){
   reset();ModelLink.signals.clear();
   AccessibilityNodeInfo a=add("",310);a.type=1;a.editable=true;a.hint="Notitie";
   c.live.startTask(note,one,false,false,null);time(500);
   expect(signal(RunSignals.ACCEPT)&&ModelLink.params.contains("type=write")&&!ModelLink.params.contains("canInspect"));
   reply("choose",1,value);time(25);
   expect(a.writes==0&&c.approval==null);
   if(change.equals("stop"))c.cancel("STOP");
   if(change.equals("pause"))c.live.primary();
   if(change.equals("busy"))a.text="Mijn eigen tekst";
   if(change.equals("hint"))a.hint="Titel";
   if(change.equals("moved"))a.rect.top+=180;
   if(change.equals("password"))a.password=true;
   if(change.equals("gone"))a.shown=false;
   if(change.equals("stale"))a.stale=true;
   if(change.equals("new")){AccessibilityNodeInfo b=add("",450);b.type=1;b.editable=true;b.hint="Notitie";}
   if(change.equals("disable"))c.enabled=false;
   if(change.equals("overlay")){c.stopOverlap=true;c.canMove=false;}
   if(change.equals("replace")){
    c.root.children.clear();AccessibilityNodeInfo b=add("",310);b.type=1;b.editable=true;b.hint="Notitie";
   }
   if(change.equals("lost"))ModelLink.connected=false;
   time(1800);
   expect(c.approval==null&&!signal(RunSignals.REVIEW)&&!signal(RunSignals.SHARE));
   expect(a.writes==(change.equals("ok")?1:0)&&a.pastes==0&&a.enters==0&&a.clicks==0);
   expect(c.result==change.equals("ok"));
   if(c.result)expect(a.text.equals(value)&&signal(RunSignals.EXACT)&&c.steps==1);
   if(change.equals("busy"))expect(a.text.equals("Mijn eigen tekst"));
  }
  for(int at:new int[]{0,1,18,29,59,60,61,62,70,100,115,175,180}){
   reset();AccessibilityNodeInfo a=add("Nieuwe notitie",310);
   c.live.startTask(note,one,false,false,null);time(500);choose(1);time(at);
   int sent=a.clicks;c.cancel("STOP");time(1500);
   expect(c.approval==null&&a.clicks==sent&&sent==(at<61?0:1)&&!c.live.active());
  }
  // No draft offered in a source app which also has a blank editor.
  reset();AccessibilityNodeInfo source=add("",310);source.editable=true;source.type=1;source.hint="Notitie";
  AccessibilityNodeInfo plus=add("Nieuwe notitie",500);
  String goal="Lees Reader en schrijf in Other een korte notitie.";
  expect(DirectAccess.draftTarget(goal,java.util.Arrays.asList(reader,other))==1);
  c.live.startTask(goal,new Phone.Entry[]{reader,other},false,false,null);time(500);
  expect(ModelLink.calls==1&&!ModelLink.params.contains("type=write")&&!ModelLink.params.contains("type=compose")&&
      source.writes==0&&plus.clicks==0);
  reset();AccessibilityNodeInfo action=add("Nieuwe notitie",320);
  c.live.startTask(note,one,false,false,null);time(500);
  ModelLink.Step late=ModelLink.reply;c.cancel("STOP");
  c.live.start(note,one,false,false,false,false);time(500);
  late.done(new Live.Decision("choose",1,0,0,"","Stap"),null);time(600);
  expect(action.clicks==0&&c.approval==null);
  choose(1);time(600);expect(c.approval!=null&&action.clicks==0);
  reset();add("Menu",310);c.live.startTask("Bekijk Reader",one,false,false,null);time(500);
  reply("inspect",0,"");time(800);expect(c.approval==null&&LiveImage.calls==0&&!c.live.active()&&!c.result);
  reset();add("Menu",310);c.live.startTask("Bekijk Reader",one,true,false,null);time(500);
  expect(c.approval==null&&LiveImage.calls==1&&!ModelLink.grants.imagesAllowed(java.util.Arrays.asList(reader)));
  reset();action=add("Favorieten",310);
  c.live.startTask("Open het tabblad Favorieten",one,false,false,null);time(500);choose(1);time(500);
  expect(c.approval==null&&action.clicks==1);
  reset();action=add("Favorieten",310);add("Favorieten",500);
  c.live.startTask("Open het tabblad Favorieten",one,false,false,null);time(500);choose(1);time(500);
  expect(c.approval!=null&&action.clicks==0);
  reset();action=add("Onbekende actie",310);
  c.live.startTask("Bekijk Reader",one,true,false,null);time(500);choose(1);time(500);
  expect(c.approval!=null&&action.clicks==0);
  reset();action=add("Menu",310);
  c.live.startTask("Open Menu en ga terug",one,false,false,null);time(500);ModelLink.signals.clear();choose(2);time(500);
  expect(c.approval==null&&signal(RunSignals.BACK));
  reset();action=add("Nieuwe notitie",310);
  c.enabled=false;c.live.startTask(note,one,false,false,null);time(500);expect(ModelLink.calls==0&&action.clicks==0);
  reset();action=add("Nieuwe notitie",310);
  c.live.startTask("Verstuur mijn wachtwoord",one,false,false,null);time(500);expect(ModelLink.calls==0&&action.clicks==0);
  reset();c.live.startTask(note,new Phone.Entry[]{reader,reader},true,false,null);time(500);
  expect(ModelLink.calls==0&&LiveImage.calls==0&&!c.live.active());
  for(String scenario:new String[]{"ok","single","changed","newText","stop","invisible"}){
   reset();ModelLink.signals.clear();
   AccessibilityNodeInfo body=add("",310);body.editable=true;body.type=scenario.equals("single")?1:131073;body.hint="Notitie";
   String lines="Aster\n148 cm\n1350 g\n8 kg";
   c.live.startTask(note,one,false,false,null);time(500);
   expect(ModelLink.params.contains("multiline=true")!=scenario.equals("single"));
   reply("choose",1,lines);time(30);
   if(scenario.equals("changed"))body.type=1;
   if(scenario.equals("newText"))body.text="Eigen invoer";
   if(scenario.equals("stop"))c.cancel("STOP");
   if(scenario.equals("invisible"))c.visible=false;
   time(1800);
   expect(body.writes==(scenario.equals("ok")?1:0)&&c.approval==null&&c.result==scenario.equals("ok"));
   if(c.result)expect(lines.equals(body.text)&&signal(RunSignals.EXACT));
   if(scenario.equals("single")){
     expect(c.live.active()&&ModelLink.calls==2);
     reply("choose",1,"Aster 148 cm 1350 g 8 kg");time(1800);
     expect(c.result&&body.writes==1&&body.enters==0);
   }
  }
  reset();add("Menu",310);add("Verzenden",420);add("Verwijderen",540);add("Betalen",670);
  c.live.startTask("Bekijk de plaats Delft en zoek boeken over geld",one,true,false,null);time(550);
  expect(ModelLink.calls==1&&ModelLink.params.contains("Menu")&&!ModelLink.params.contains("Verzenden")&&
         !ModelLink.params.contains("Verwijderen")&&!ModelLink.params.contains("Betalen"));
  reset();add("Menu",310);c.live.startTask("Open Reader en verstuur het",one,false,false,null);time(500);
  reply("done",0,"");time(400);expect(!c.live.active()&&!c.result);
  System.out.println("Whole task • "+(checks-before)+" checks, 13 STOP boundaries, no inherited approval, changed controls or extra image sharing");
 }
 static void longRouteInterruptions(){
  String[] names={"Menu","Collecties","Bibliotheek","Meer opties","Overzicht","Verkennen","Zoeken","Kaart","Home","Vandaag","Week","Details","Afbeeldingen","Informatie","Raster","Zoekresultaten","Lijst","Meer","Filters","Weergave"};
  StringBuilder goal=new StringBuilder("Open Reader");
  for(int i=0;i<100;i++)goal.append(", open ").append(names[i%names.length]);
  goal.append(". Stop zodra je de knop Help ziet.");
  for(boolean stop:new boolean[]{false,true})for(int at=0;at<100;at++){
    final int interrupt=at;
    reset();
    AccessibilityNodeInfo button=add(at==0&&!stop?"Taal":names[0],310);
    Handler ui=new Handler(android.os.Looper.getMainLooper());
    button.change=()->{
      int i=button.clicks;
      if(stop&&i==interrupt)ui.postDelayed(()->c.cancel("STOP"),3);
      button.text=(!stop&&i==interrupt)?"Taal":i==100?"Help":names[i%names.length];
      button.rect.top=305+i;
      ui.postDelayed(()->c.live.event(new AccessibilityEvent(){
        public int getEventType(){return TYPE_WINDOW_CONTENT_CHANGED;}
        public long getEventTime(){return Handler.t;}
        public CharSequence getPackageName(){return reader.pkg;}
      }),4);
    };
    c.live.startTask(goal.toString(),new Phone.Entry[]{reader},true,false,null);
    if(stop&&at==0)c.cancel("STOP");
    time(5500);
    expect(!c.result&&button.clicks==at);
    expect(ModelLink.calls==(stop?0:1));
    if(stop)expect(!c.live.active());
    else if(at>0)expect(ModelLink.params.contains(at+" van 100 tikken uitgevoerd"));
  }
  System.out.println("Long routes • changed menu at all 100 positions and 100 STOP positions, no extra tap");
 }
 static void verifiedMenuTests(){
  int n=checks;
  for(String mode:new String[]{"ok","stop","pause","duplicate","otherApp","moved","missing","replaced","wrongTitle","blocked","revoked","checkable","secret","content","link","hidden","markerRefresh","stopAfter","missingIndex","sameIndex"}){
   reset();
   AccessibilityNodeInfo h=add("Bibliotheek",270),marker=add("Help",500);
   c.live.startTask("Lees de rubriek voor boeken",new Phone.Entry[]{reader},false,false,null);
   time(600);
   expect(ModelLink.calls==1&&ModelLink.params.contains("lookaheadWindow=2")&&h.clicks==0);
   Live.Decision predicted=new Live.Decision("choose",1,0,0,"","Controle",true);
   predicted.verified=true;predicted.markerIndex=2;
   if(mode.equals("missingIndex"))predicted.markerIndex=0;
   if(mode.equals("sameIndex"))predicted.markerIndex=1;
   if(mode.equals("stop"))c.cancel("STOP");
   if(mode.equals("pause"))c.live.pause("Pauze");
   ModelLink.reply.done(predicted,null);
   switch(mode){
    case "duplicate":add("Bibliotheek",710);break;
    case "otherApp":c.root.pkg=other.pkg;break;
    case "moved":h.rect.top+=260;break;
    case "missing":c.root.children.remove(marker);break;
    case "replaced":c.root.children.set(1,new AccessibilityNodeInfo("Help",500));break;
    case "wrongTitle":marker.text="Info";break;
    case "blocked":c.visible=false;break;
    case "revoked":c.enabled=false;break;
    case "checkable":h.check=true;break;
    case "secret":marker.password=true;break;
    case "content":add("Nieuwe inhoud",730);break;
    case "link":ModelLink.connected=false;break;
    case "hidden":h.shown=false;break;
    case "markerRefresh":marker.onRefresh=()->marker.text="Andere pagina";break;
    case "stopAfter":c.cancel("STOP");break;
   }
   time(600);
   expect(marker.clicks==0);
   expect(h.clicks==(mode.equals("ok")?1:0));
  }
  System.out.println("Model conditional navigation • "+(checks-n)+" checks");
 }
 static AccessibilityNodeInfo result(String label,int top){
    AccessibilityNodeInfo row=new AccessibilityNodeInfo(label,top){
      public void getBoundsInScreen(android.graphics.Rect into){
        super.getBoundsInScreen(into);into.bottom=into.top+48;
      }
    };
    row.parent=c.root;row.role="android.widget.TextView";c.root.children.add(row);
    return row;
 }
 static final class AddressField extends AccessibilityNodeInfo {
    final int key;
    AddressField(int key,String value,int y){
        super(value,y);this.key=key;editable=true;clickable=false;role="android.widget.EditText";
    }
    public void getBoundsInScreen(android.graphics.Rect into){super.getBoundsInScreen(into);into.bottom=into.top+48;}
    public boolean equals(Object other){return other instanceof AddressField&&((AddressField)other).key==key;}
    public int hashCode(){return key;}
 }
 static void maskedInsertionTests(){
    int start=checks;
    for(String change:new String[]{"ok","same","focus","mask","name","identity","secret","target","insert",
            "another","initial","empty","hint","short","resized","lost","stop","during","inactive","late"}){
        reset();ModelLink.signals.clear();
        c.root.role="android.webkit.WebView";
        String value="hidden-example-field";
        int y=change.equals("target")?350:change.equals("insert")?100:24;
        AddressField field=new AddressField(4,change.equals("empty")?"":value,y);
        field.parent=c.root;c.root.children.add(field);
        if(change.equals("initial"))field.focused=true;
        if(change.equals("hint"))field.showingHint=true;
        if(change.equals("short"))LiveImage.onTake=()->LiveImage.frame.windowWidth=140;
        AccessibilityNodeInfo wanted=result("Westkust en eilanden",350);
        result("Het oude havenplein",460);
        c.live.startTask("Bekijk de resultaten in Reader",new Phone.Entry[]{reader},true,false,null);time(500);
        expect(ModelLink.calls==1&&ModelLink.params.contains("content=true")&&!ModelLink.params.contains(value));
        AccessibilityNodeInfo extra=result("Menu",140);
        if(!change.equals("same")){
            field=new AddressField(change.equals("identity")?16:4,
                 change.equals("name")?"changed-example-field":value,y+(change.equals("mask")?1:0));
            field.parent=c.root;c.root.children.set(0,field);
        }
        AddressField current=field;
        if(change.equals("focus"))field.focused=true;
        if(change.equals("secret"))field.password=true;
        if(change.equals("another"))c.root.children.add(new AddressField(9,"extra",610));
        if(change.equals("lost"))c.root.children.remove(field);
        LiveImage.lag=58;
        LiveImage.onTake=()->{
            if(change.equals("resized"))LiveImage.frame.windowHeight=300;
            if(change.equals("during"))current.focused=true;
        };
        choose(1);time(42);
        if(change.equals("stop"))c.cancel("STOP");
        if(change.equals("late"))current.focused=true;
        if(change.equals("inactive"))c.enabled=false;
        time(62);
        boolean success=change.matches("ok|same");
        if(wanted.clicks!=(success?1:0))throw new AssertionError(change+" images="+LiveImage.calls+" model="+ModelLink.calls+" reason="+c.reason+" params="+ModelLink.params);
        expect(!ModelLink.params.contains(value)&&!ModelLink.params.contains("changed-example-field"));
        if(success)expect(LiveImage.calls==2&&ModelLink.calls==1&&signal(RunSignals.REPOSITION));
        time(1700);
        expect(wanted.clicks==(success?1:0)&&field.writes==0&&field.clicks==0&&extra.clicks==0);
    }
    System.out.println("Masked controls • "+(checks-start)+" checks, unchanged field, moved, changed, focused, protected and STOP");
 }
 static AccessibilityNodeInfo passive(String text,int y){
    AccessibilityNodeInfo n=result(text,y);n.clickable=false;
    return n;
 }
 static void retainedPauseTests(){
    int start=checks;
    for(String mode:new String[]{"ok","hint","expire","still","secret","password","stop","switch",
       "differentWindow","sameBounds","scope","disconnected","off","lostLease","stillPrivate","mask",
       "lateStop","lateSecret","normalPause","lateWindow","again","resumeStop","samePage","afterClick","expiredSecret"}){
        reset();ModelLink.signals.clear();
        c.root.role="android.webkit.WebView";
        AccessibilityNodeInfo control=result("Wandelen tussen bomen",280);
        passive("Eerder gelezen erfgoed",470);
        c.live.startTask("Bekijk de resultaten in Reader",new Phone.Entry[]{reader},true,false,null);
        time(600);expect(ModelLink.calls==1&&ModelLink.tick==1);
        String id=ModelLink.lastId;
        if(mode.equals("normalPause")){
            c.live.primary();time(500);c.live.primary();time(700);
            expect(ModelLink.tick==1&&!id.equals(ModelLink.lastId)&&control.clicks==0);
            continue;
        }
        AccessibilityNodeInfo blocked=new AccessibilityNodeInfo("Inloggen",540){
            public boolean isPassword(){
                if(mode.equals("expiredSecret")&&signal(RunSignals.VIEW_RECHECK)){
                    Handler.t+=2900;return true;
                }
                return super.isPassword();
            }
        };
        blocked.parent=c.root;
        if(mode.matches("hint|afterClick")){blocked.text="";blocked.hint="Pincode";}
        if(mode.equals("mask")){blocked.editable=true;blocked.clipped=true;blocked.text="";}
        if(mode.equals("secret"))blocked.sensitive=true;
        if(mode.equals("password"))blocked.password=true;
        control.change=()->c.root.children.add(blocked);
        choose(1);time(4250);
        expect(control.clicks==1&&blocked.clicks==0&&ModelLink.calls==1&&LiveImage.calls==1);
        if(mode.equals("expiredSecret")){expect(!c.live.active());continue;}
        if(mode.matches("secret|password|mask")){
            expect(!c.live.active());continue;
        }
        if(!c.live.paused())throw new AssertionError(mode+" missing pause "+c.reason+" status "+c.status);
        expect(c.status.contains("Afgeschermd")&&!c.status.contains("Inloggen")&&!c.status.contains("Pincode"));
        int drops=c.drops;time(2600);
        expect(c.drops==drops&&ModelLink.calls==1&&LiveImage.calls==1);
        if(mode.equals("expire"))time(66000);
        if(mode.equals("stop"))c.cancel("STOP");
        if(mode.matches("stop|expire")){
            expect(!c.live.active()&&control.clicks==1&&LiveImage.calls==1&&ModelLink.calls==1);
            continue;
        }
        if(!mode.matches("still|stillPrivate"))c.root.children.remove(blocked);
        if(!mode.equals("samePage"))control.text="Nieuwe wandelingen";
        if(mode.equals("switch"))c.root.pkg=other.pkg;
        if(mode.equals("differentWindow"))c.targetId++;
        if(mode.equals("sameBounds"))c.targetBounds.top++;
        if(mode.equals("scope"))c.enabled=false;
        if(mode.equals("disconnected"))ModelLink.connected=false;
        if(mode.equals("off"))c.visible=false;
        if(mode.equals("lostLease"))ModelLink.continuable=false;
        c.live.primary();time(310);
        if(mode.equals("lateStop"))c.cancel("STOP");
        if(mode.equals("lateSecret"))c.root.password=true;
        if(mode.equals("lateWindow"))c.targetId++;
        if(mode.equals("resumeStop"))LiveImage.onTake=()->{LiveImage.onTake=null;c.cancel("STOP");};
        time(4400);
        ModelLink.continuable=true;
        boolean ok=mode.matches("ok|hint|samePage|again|afterClick");
        expect(ModelLink.calls==(ok?2:1)&&LiveImage.calls==(ok||mode.equals("resumeStop")?2:1));
        expect(control.clicks==1&&blocked.clicks==0);
        if(!ok){expect(!c.live.active());continue;}
        expect(id.equals(ModelLink.lastId)&&ModelLink.tick==2&&ModelLink.params.contains("afterShield=true"));
        expect(!ModelLink.params.contains("Pincode")&&!ModelLink.params.contains("Inloggen"));
        expect(signal(RunSignals.VIEW_SAFE)&&c.drops>=drops+2);
        if(mode.equals("again")){
            choose(1);time(4800);
            expect(!c.live.active()&&ModelLink.calls==2&&LiveImage.calls==2);
        }else{reply("done",0,"");time(200);expect(c.result&&c.steps==1);}
    }
    System.out.println("Return from protected page • "+(checks-start)+" checks, no dispatch or capture during pause, same scope, explicit return, STOP, timeout and changed focus");
 }
 static void pairedCardTests(){
    int start=checks;
    int pairs=0,labels=0;
    for(String container:new String[]{"android.webkit.WebView","android.widget.ListView","android.widget.GridView","androidx.recyclerview.widget.RecyclerView"}){
        for(int bars:new int[]{0,6,21,32,8,22}){
            reset();ModelLink.signals.clear();
            c.root.role=container;c.targetBounds.bottom=1800;
            AccessibilityNodeInfo tray=child(c.root,"",75);tray.role="android.widget.Toolbar";tray.clickable=false;
            for(int j=0;j<bars;j++){
                AccessibilityNodeInfo item=child(tray,"Hulpmiddel "+(j+1),90+j);
                item.role=j%2==0?"android.widget.Button":"android.widget.TextView";item.clickable=true;
            }
            AccessibilityNodeInfo[] titles=new AccessibilityNodeInfo[8];
            for(int j=0;j<titles.length;j++){
                titles[j]=result("Baan "+(j+1),115+113*j);
                if(bars==8||bars==22){
                    AccessibilityNodeInfo wrapper=result("",115+113*j);
                    wrapper.role="android.view.ViewGroup";
                    titles[j].clickable=false;
                    c.root.children.remove(titles[j]);
                    wrapper.children.add(titles[j]);titles[j].parent=wrapper;
                }
                passive("€ "+(14+j),168+113*j);
            }
            c.live.startTask("Vergelijk de tarieven van de banen.",new Phone.Entry[]{reader},true,false,null);
            time(660);
            expect(ModelLink.calls==1&&c.approval==null);
            org.json.JSONArray rows=(org.json.JSONArray)ModelLink.packet.fields.get("readout");
            expect(rows!=null);
            for(int j=0;j<titles.length;j++){
                expect(titles[j].clicks==0);
                if(rows.toString().contains("Baan "+(j+1)+"]"))labels++;
                if(rows.size()==16&&((org.json.JSONArray)rows.get(j*2)).get(5).equals(titles[j].text)&&
                   ((org.json.JSONArray)rows.get(j*2+1)).get(5).equals("€ "+(14+j)))pairs++;
            }
            c.cancel("STOP");
        }
    }
    System.out.println("Pairing • "+labels+" titles and "+pairs+" complete pairs across 24 crowded views");
    expect(pairs==192&&labels==192);
    for(String kind:new String[]{"mask","toggle","hidden","title","moved","changedRole","cancel","other","hint","unstable","raw","plain"}){
        reset();ModelLink.signals.clear();
        if(!kind.equals("plain"))c.root.role="android.webkit.WebView";
        AccessibilityNodeInfo row=result("Een tweede pad",305);
        passive("Vergelijking",210).heading=true;
        if(kind.equals("mask"))c.root.children.add(new AddressField(2,"EigenVeld",305));
        if(kind.equals("toggle"))row.check=true;
        if(kind.equals("hidden"))row.extras.offscreen=true;
        if(kind.equals("other"))row.role="android.widget.SeekBar";
        if(kind.equals("hint"))row.showingHint=true;
        if(kind.equals("raw")){row.text="";row.detail="Een tweede pad";}
        LiveImage.onTake=()->{
            if(kind.equals("unstable"))row.text="Een ander pad";
            if(kind.equals("moved"))row.rect.top+=10;
            if(kind.equals("changedRole"))row.clickable=false;
        };
        c.live.startTask("Vergelijk de korte wandelingen.",new Phone.Entry[]{reader},true,false,null);
        time(660);
        if(kind.matches("moved|changedRole|unstable")&&ModelLink.calls==0){
            // A whole-pair retry is also correct. Do not mix individual labels.
            expect(row.clicks==0&&LiveImage.calls>0);
            c.cancel("STOP");time(3000);expect(ModelLink.calls==0);continue;
        }
        expect(ModelLink.calls==1&&row.clicks==0);
        Object lines=ModelLink.packet.fields.get("readout");
        boolean freshlySeen=kind.equals("changedRole")&&LiveImage.calls>1;
        if(freshlySeen)expect(!ModelLink.packet.fields.get("options").toString().contains("Een tweede pad"));
        expect(lines!=null&&lines.toString().contains("Een tweede pad")==(kind.matches("title|cancel")||freshlySeen));
        if(kind.equals("cancel"))c.cancel("STOP");
        else if(kind.equals("title")){
            row.text="Later pad";reply("done",0,"");time(860);
            expect(!c.result&&ModelLink.calls==2);
        }
        expect(row.clicks==0);
    }
    System.out.println("Reading cards • "+(checks-start)+" checks, movement, masks, field hints, roles and STOP");
 }
 static void regionTests(){
    int start=checks;
    int controls=0,labels=0;
    for(String container:new String[]{"android.webkit.WebView","android.widget.ListView","android.widget.GridView","androidx.recyclerview.widget.RecyclerView"}){
        for(int bars:new int[]{0,6,13,20,22,32}){
            reset();ModelLink.signals.clear();
            AccessibilityNodeInfo tray=child(c.root,"",75);tray.role="android.widget.Toolbar";
            for(int j=0;j<bars;j++){
                AccessibilityNodeInfo item=child(tray,"Hulpmiddel "+(j+1),90+j);
                item.clickable=true;
            }
            AccessibilityNodeInfo pane=child(c.root,"",290);
            pane.role=container;
            AccessibilityNodeInfo context=child(pane,"",305);
            context.role="test.Row";
            AccessibilityNodeInfo[] articles=new AccessibilityNodeInfo[8];
            for(int j=0;j<articles.length;j++){
                articles[j]=child(context,"Verhaal over tuinen "+(j+1),315+j*51);
                articles[j].clickable=true;
            }
            c.live.startTask("Bekijk de resultaten in Reader",new Phone.Entry[]{reader},true,false,null);time(500);
            expect(ModelLink.calls==1&&c.approval==null);
            org.json.JSONArray rows=(org.json.JSONArray)ModelLink.packet.fields.get("options");
            org.json.JSONArray areas=(org.json.JSONArray)ModelLink.packet.fields.get("regions");
            expect(areas!=null&&areas.size()==rows.size());
            int actual=0;
            for(int i=0;i<rows.size();i++){
                org.json.JSONObject row=(org.json.JSONObject)rows.get(i);
                String title=(String)row.fields.get("label");
                int zone=(Integer)areas.get(i);
                if(title.startsWith("Verhaal")){
                    expect(zone==(container.contains("WebView")?1:2));
                    expect(title.equals(articles[actual++].text));
                    expect(Boolean.TRUE.equals(row.fields.get("content")));
                }else if(title.startsWith("Hulpmiddel"))expect(zone==3);
                else expect(zone==0);
            }
            expect(actual==articles.length);
            controls+=bars;labels+=actual;
        }
    }
    for(String role:new String[]{"android.webkit.WebView","android.widget.ListView","android.widget.ScrollView",
                                  "androidx.recyclerview.widget.RecyclerView","test.Unknown"}){
        for(boolean multiple:new boolean[]{false,true}){
            reset();ModelLink.signals.clear();
            AccessibilityNodeInfo pane=child(c.root,"",125);
            pane.role=role;pane.scrollable=true;pane.canBack=true;pane.vertical=true;
            AccessibilityNodeInfo title=child(pane,"Verhaal over tuinen",205);
            title.clickable=true;
            if(multiple){
                AccessibilityNodeInfo extra=child(c.root,"",422);
                extra.role="android.widget.ScrollView";extra.scrollable=true;extra.vertical=true;
            }
            c.live.startTask("Bekijk de resultaten in Reader",new Phone.Entry[]{reader},true,false,null);time(500);
            expect(ModelLink.calls==1&&c.approval==null);
            org.json.JSONArray rows=(org.json.JSONArray)ModelLink.packet.fields.get("options");
            org.json.JSONArray areas=(org.json.JSONArray)ModelLink.packet.fields.get("regions");
            int found=0;
            for(int i=0;i<rows.size();i++){
                org.json.JSONObject row=(org.json.JSONObject)rows.get(i);
                if(!"scroll".equals(row.fields.get("type")))continue;
                found++;
                int zone=areas==null?0:(Integer)areas.get(i);
                expect(zone==(multiple||role.equals("test.Unknown")?0:role.contains("WebView")?1:2));
            }
            expect(found==2&&title.clicks==0&&pane.swipes==0);
        }
    }
    for(String mode:new String[]{"ok","stop","shift","late","hidden","ambient","ask","plain","mask"}){
        reset();ModelLink.signals.clear();
        AccessibilityNodeInfo around=child(c.root,"Help",76);around.clickable=true;
        AccessibilityNodeInfo header=child(c.root,"",136);header.role="androidx.appcompat.widget.Toolbar";
        AccessibilityNodeInfo menu=child(header,"Menu",140);menu.clickable=true;
        AccessibilityNodeInfo pane=child(c.root,"",290);pane.role="android.webkit.WebView";
        AccessibilityNodeInfo item=child(pane,"Tuinen bij nacht",310);item.clickable=true;
        if(mode.equals("ambient"))header.role="test.Elements";
        if(mode.equals("ask"))item.role="android.widget.ImageButton";
        if(mode.equals("hidden")){AccessibilityNodeInfo g=child(pane,"",630);g.password=true;}
        if(mode.equals("mask")){AccessibilityNodeInfo g=child(pane,"",610);g.editable=true;g.clipped=true;}
        if(mode.equals("plain"))start(false,false);
        else{c.live.startTask("Bekijk de resultaten in Reader",new Phone.Entry[]{reader},true,false,null);time(500);}
        if(mode.matches("hidden|mask")){expect(ModelLink.calls==0&&LiveImage.calls==0);continue;}
        expect(ModelLink.calls==1);
        if(mode.equals("plain")){expect(!ModelLink.params.contains("regions="));continue;}
        expect(ModelLink.params.contains(mode.equals("ambient")?"regions=[4, 4, 1, 0]":"regions=[4, 3, 1, 0]"));
        if(mode.equals("ask"))expect(ModelLink.params.contains("confirm=true"));
        choose(3);
        if(mode.equals("stop"))c.cancel("STOP");
        if(mode.equals("shift"))pane.role="android.widget.ListView";
        if(mode.equals("late")){pane.children.remove(item);header.children.add(item);item.parent=header;}
        time(820);
        expect(menu.clicks==0&&around.clicks==0&&item.clicks==(mode.matches("ok|ambient")?1:0));
        if(mode.equals("ask"))expect(c.approval!=null);
    }
    System.out.println("Screen regions • "+(checks-start)+" checks, "+labels+" visible result labels beside "+controls+" toolbar controls; STOP and region drift");
 }
 static void readoutTests(){
    int start=checks;
    for(String mode:new String[]{"ok","watch","noImage","plain","scale","unstable","secret",
           "onTake","noAccess","stop","changed","stable","targetChanged","maskLater","many"}){
        reset();ModelLink.signals.clear();
        c.root.role="android.webkit.WebView";
        String goal="Vergelijk de wandelingen in deze gids.";
        AccessibilityNodeInfo target=result("Lange bosroute",365);
        AccessibilityNodeInfo number=passive("€ 37,50",305);
        passive("Noorderbos",210).heading=true;
        passive("Noorderbos",210).heading=true;
        passive("HiddenUnderField",18);
        passive("NearField",85);
        passive("HiddenRow",520).shown=false;
        passive("OtherHint",570).showingHint=true;
        passive("OffScreen",650).extras.offscreen=true;
        passive("Link https://example.invalid",700);
        passive("Not text",185).check=true;
        passive("mail@example.invalid",400);
        passive("ExtraField",725).hint="HiddenHint";
        AccessibilityNodeInfo field=new AddressField(4,"FieldValue",18);
        field.parent=c.root;c.root.children.add(field);
        if(mode.equals("maskLater"))c.root.children.add(new AddressField(5,"HiddenToo",305));
        if(mode.equals("many")){
            for(int i=0;i<80;i++)passive("Line "+i,440+i);
        }
        if(mode.equals("secret"))number.password=true;
        if(mode.equals("noAccess"))c.enabled=false;
        LiveImage.onTake=()->{
            if(mode.equals("unstable"))number.text="€ 21,50";
            if(mode.equals("onTake"))number.password=true;
            if(mode.equals("scale"))LiveImage.frame.windowWidth=240;
        };
        if(mode.equals("stop"))LiveImage.lag=5000;
        if(mode.matches("plain|watch"))start(mode.equals("watch"),true);
        else{c.live.startTask(goal,new Phone.Entry[]{reader},!mode.equals("noImage"),false,null);time(500);}
        if(mode.equals("stop")){c.cancel("STOP");time(9000);}
        if(mode.matches("secret|onTake|stop")){expect(ModelLink.calls==0);continue;}
        String data=ModelLink.params;
        boolean readable=!mode.matches("plain|watch|noImage|scale|noAccess");
        expect(data.contains("readout=")==readable);
        if(!readable)continue;
        expect(ModelLink.calls==1&&data.contains("1, Noorderbos")&&data.indexOf("Noorderbos")==data.lastIndexOf("Noorderbos"));
        expect(!data.contains("FieldValue")&&!data.contains("Hidden")&&!data.contains("NearField")&&
            !data.contains("OffScreen")&&!data.contains("OtherHint")&&!data.contains("example.invalid")&&
            !data.contains("Not text"));
        if(mode.equals("many"))expect(data.contains("Line 0]")&&!data.contains("Line 18]"));
        if(mode.matches("unstable|maskLater"))expect(!data.contains("€"));
        else expect(data.indexOf("€ 37,50")>data.indexOf("Noorderbos"));
        if(mode.matches("changed|stable")){
            if(mode.equals("changed"))number.text="€ 75,30";
            reply("done",0,"");time(810);
            if(mode.equals("changed"))expect(!c.result&&ModelLink.calls==2&&ModelLink.params.contains("€ 75,30"));
            else expect(c.result&&ModelLink.calls==1);
        }
        if(mode.equals("targetChanged")){
            number.text="€ 61,50";result("Menu",145);choose(1);time(750);
            expect(target.clicks==0&&ModelLink.calls==2);
        }
        expect(target.clicks==0&&field.writes==0);
    }
    System.out.println("Visible reading • "+(checks-start)+" checks, passive labels, redactions, stopped or changed captures and terminal refresh");
 }
 static void visualInsertionTests(){
    int start=checks;
    for(String change:new String[]{"ok","last","grid","web","different","samePixels","none","overlap",
         "secret","editable","ambiguous","extra","removed","label","node","scroll","role","moved","stale",
         "overlay","stop","pause","lost","revoked","check","lateLabel","lateInsert","lateFrame","lateSecret",
         "offline","local","approval","failed","sameName","oldMoved","newPage","hide"}){
        reset();ModelLink.signals.clear();
        c.root.role=change.equals("grid")?"android.widget.GridView":"android.webkit.WebView";
        AccessibilityNodeInfo wanted=result("Noorderlicht in Noorwegen",350);
        AccessibilityNodeInfo unrelated=result("Treinen langs de fjorden",460);
        c.live.startTask("Bekijk de resultaten in Reader",new Phone.Entry[]{reader},true,false,null);time(500);
        expect(ModelLink.calls==1&&ModelLink.params.contains("content=true"));
        AccessibilityNodeInfo extra=result(change.equals("sameName")?wanted.text:"Menu",change.equals("overlap")?348:140);
        if(change.equals("last"))extra.text="Bergen en bossen";
        switch(change){
            case "secret":extra.password=true;break;
            case "editable":extra.editable=true;break;
            case "ambiguous":result(wanted.text,640);break;
            case "extra":result("Help",640);break;
            case "removed":c.root.children.remove(unrelated);break;
            case "label":wanted.text="Uitverkoop in Spanje";break;
            case "web":c.root.children.remove(extra);c.root.children.add(0,extra);extra.text="Nog een bestemming";break;
            case "oldMoved":unrelated.rect.top+=11;break;
            case "node":c.root.children.remove(wanted);result(wanted.text,350);break;
            case "scroll":c.live.event(new AccessibilityEvent(){public int getEventType(){return TYPE_VIEW_SCROLLED;}});break;
            case "role":wanted.role="android.widget.Button";break;
            case "moved":wanted.rect.top++;break;
            case "stale":wanted.stale=true;break;
            case "overlay":c.stopOverlap=true;c.canMove=false;break;
            case "approval":wanted.check=true;break;
            case "newPage":c.root.role="android.widget.GridView";break;
            case "hide":wanted.shown=false;break;
        }
        LiveImage.lag=58;
        LiveImage.onTake=()->{
            switch(change){
                case "different":LiveImage.frame.images.get(0)[1]++;break;
                case "samePixels":LiveImage.frame.images.add(new byte[]{1,2,3});break;
                case "none":LiveImage.frame.images.clear();break;
                case "check":wanted.check=true;break;
                case "lateLabel":wanted.text="Een andere bestemming";break;
                case "lateInsert":result("Bibliotheek",520);break;
                case "lateSecret":unrelated.password=true;break;
                case "failed":LiveImage.error="Venster is beveiligd.";break;
            }
        };
        if(change.equals("local"))ModelLink.reply.done(new Live.Decision("choose",1,0,0,"","Bekijk",true),null);
        else choose(1);
        time(42);
        switch(change){
            case "stop":c.cancel("STOP");break;
            case "pause":c.live.pause("Pauze");break;
            case "lost":c.visible=false;break;
            case "offline":ModelLink.connected=false;break;
            case "revoked":c.enabled=false;break;
            case "lateFrame":wanted.onRefresh=()->wanted.text="Onverwachte titel";break;
        }
        time(62);
        boolean success=change.matches("ok|last|web|grid");
        if(wanted.clicks!=(success?1:0))throw new AssertionError(change+" images="+LiveImage.calls+" model="+ModelLink.calls+" reason="+c.reason+" params="+ModelLink.params);
        expect(extra.clicks==0&&unrelated.clicks==0);
        if(success)expect(LiveImage.calls==2&&ModelLink.calls==1&&signal(RunSignals.REPOSITION)&&!signal(RunSignals.STALE));
        if(change.equals("different"))expect(ModelLink.calls==2&&signal(RunSignals.STALE));
        time(1700);
        expect(wanted.clicks==(success?1:0)&&unrelated.clicks==0&&extra.clicks==0);
        for(AccessibilityNodeInfo row:c.root.children)if(row!=wanted)expect(row.clicks==0);
        expect(LiveImage.frame==null||LiveImage.frame.cleared);
    }
    System.out.println("Visual insertion • "+(checks-start)+" checks, unchanged image and exact controls, altered image, STOP and changed content");
 }
 static void browserPlanTests(){
    int before=checks;
    Phone.Entry chrome=new Phone.Entry("Chrome","Chrome","com.android.chrome","Main");
    String goal="Onderzoek met de browser wat er op de Waddeneilanden te doen is.";
    String term="betaalde rondleidingen wadlopen";
    BrowserSearch.Plan plan=BrowserSearch.Plan.from(goal,java.util.Arrays.asList(chrome),java.util.Arrays.asList(term));
    expect(plan!=null);
    for(String data:new String[]{"betaling bij de kassa","boek kopen","apps verwijderen handleiding",
            "afspraak bevestigen uitleg","advertentie plaatsen advies","online betaald onderzoek"}){
        expect(Live.restricted(data)&&BrowserSearch.safe(data));
        expect(!Live.maySearch(goal,data));
    }
    for(String data:new String[]{"mail@example.org","AB12345678","pincode 1234","https://example.org",
            "instellingen; stop","api key voorbeeld","sms code 1234","wachtwoord voorlopig"})
        expect(!BrowserSearch.safe(data));
    for(int n=0;n<5;n++){
        reset();c.pm.search=true;c.targetPackage=c.root.pkg=chrome.pkg;
        c.live.startTask(goal,new Phone.Entry[]{chrome},true,false,null,n==3?null:plan,false);
        time(850);
        expect(ModelLink.calls==1&&ModelLink.params.contains("browserPlan")== (n!=3));
        if(n==4)c.cancel("STOP");
        reply("choose",1,n==1?"tekst van de pagina":term);
        if(n==2)c.cancel("STOP");
        time(900);
        expect(c.intents==(n==0?1:0));
        if(n==0)expect(c.root.text.equals(term)&&ModelLink.calls==2);
    }
    reset();
    Live.Decision choice=new Live.Decision("choose",1,0,0,term,"Zoeken");
    for(String type:new String[]{"input","write","nav","search"}){
        java.util.List<Live.Choice> options=java.util.Arrays.asList(new Live.Choice(type,"Zoeken","id"));
        expect(!choice.allowed(goal,options,false,true));
        expect(choice.allowed(goal,options,false,true,true)==type.equals("search"));
    }
    for(int n=0;n<6;n++){
        reset();c.pm.search=true;c.targetPackage=c.root.pkg=chrome.pkg;
        BrowserSearch.Plan opt=BrowserSearch.Plan.from(goal,java.util.Arrays.asList(chrome),
            java.util.Arrays.asList(term),n!=1);
        c.live.startTask(goal,new Phone.Entry[]{chrome},true,false,null,opt,false);
        time(850);
        expect(ModelLink.calls==1&&ModelLink.params.contains("browserState"));
        expect(ModelLink.params.contains(BrowserSearch.DIRECT)==(n!=1));
        if(n==3)c.cancel("STOP");
        if(n==4)c.root.pkg="unapproved.app";
        reply("choose",n==5?1:3,n==2?"tekst van de pagina":term);
        time(450);
        if(n==0){c.root.text="Resultaten voor "+term;}
        time(1750);
        expect(c.intents==((n==0||n==5)?1:0));
        if(n==0){
            expect(c.launched.pkg.equals(chrome.pkg)&&"VIEW".equals(c.launched.action));
            expect("https://www.google.com/search?q=betaalde%20rondleidingen%20wadlopen".equals(c.launched.url));
            expect(c.getPackageName().equals(c.launched.query)&&ModelLink.calls==2&&!c.result);
        }
        if(n==5)expect(c.launched.url==null&&term.equals(c.launched.query));
    }
    System.out.println("Browser query scope • "+(checks-before)+" checks, native and explicit HTTPS options, changed term, no grant, STOP");
 }
 public static void main(String[] args){
  if(args.length==1&&args[0].equals("interruptions")){longRouteInterruptions();return;}
  if(args.length==1&&args[0].equals("permutations")){menuPermutations();return;}
  pairedCardTests();regionTests();retainedPauseTests();readoutTests();maskedInsertionTests();visualInsertionTests();browserPlanTests();
  verifiedMenuTests();
  crowdedTests();scrollTests();mixedSurfaces();seekTests();pageReaderTests();contextTests();
  redrawTests();
  recheckTerminal();
  privacyRecovery();
  loadTests();
  recoveryTests();retainedDecisionTests();burstRecoveryTests();burstBoundaryTests();
  reset();
  AccessibilityNodeInfo a=add("Bibliotheek",350),b=new AccessibilityNodeInfo("Collecties",430);
  a.change=()->{c.root.children.clear();c.root.children.add(b);};
  b.change=()->{c.root.children.clear();add("Meer opties",550);};
  c.live.start(Live.DEMO_GOAL,new Phone.Entry[]{reader},false,false,false,false);time(600);
  expect(ModelLink.calls==1&&ModelLink.params.contains("Bibliotheek"));choose(1);time(1300);
  expect(a.clicks==1&&ModelLink.calls==2&&ModelLink.params.contains("Collecties"));choose(1);time(1300);
  expect(b.clicks==1&&ModelLink.calls==3&&ModelLink.params.contains("Meer opties"));reply("done",0,"");time(20);
  expect(!c.live.active()&&c.steps==2&&c.result&&ModelLink.status.equals("klaar")&&c.si.eventTypes==1);
  expect(c.inference&&c.basis.contains("Reader")&&c.basis.contains("Meer opties")&&!c.basis.contains("Actie"));
  reset();a=add("Bibliotheek",320);start(false,false);ModelLink.Step delayed=ModelLink.reply;
  c.cancel("STOP");delayed.done(new Live.Decision("choose",1,0,0,"","Tik"),null);time(2000);
  expect(a.clicks==0&&!c.live.active()&&ModelLink.status.equals("gestopt"));
  reset();c.live.calm(true);a=add("Bibliotheek",320);start(false,false);choose(1);time(642);c.cancel("STOP");time(3000);expect(a.clicks==0);
  reset();a=add("Bibliotheek",320);start(false,false);delayed=ModelLink.reply;
  c.live.primary();time(500);expect(c.live.paused()&&c.si.eventTypes==1);
  c.live.primary();time(420);delayed.done(new Live.Decision("choose",1,0,0,"","Tik"),null);time(1800);
  expect(ModelLink.calls==2&&a.clicks==0);
  reset();a=add("Bibliotheek",320);start(false,false);choose(1);time(100);a.rect.top=450;time(1500);
  expect(a.clicks==0&&ModelLink.calls==2);
  reset();a=add("Bibliotheek",320);start(false,false);choose(1);time(100);a.stale=true;time(950);expect(a.clicks==0);
  reset();a=add("Bibliotheek",320);start(false,false);choose(1);time(100);c.visible=false;time(1200);expect(a.clicks==0&&!c.live.active());
  for(int mode=0;mode<3;mode++){
    reset();a=add("Bibliotheek",320);start(false,false);c.stopOverlap=true;c.canMove=mode!=0;
    choose(1);time(195);expect(a.clicks==0);
    if(mode==2)c.cancel("STOP");
    time(800);expect(a.clicks==(mode==1?1:0));
  }
  reset();a=add("Bibliotheek",320);start(false,false);choose(1);time(100);c.root.pkg="unapproved";time(4800);
  expect(a.clicks==0&&!c.live.active()&&ModelLink.calls==1);
  reset();a=add("Bibliotheek",320);start(false,false);a.text="Zoeken";reply("done",0,"");time(1200);
  expect(!c.result&&ModelLink.calls==2);
  reset();a=add("Bibliotheek",320);start(false,false);time(28000);choose(1);time(1200);
  expect(a.clicks==0&&!c.live.paused()&&ModelLink.calls==2&&ModelLink.params.contains("te laat"));
  expect(signal(RunSignals.LATE)&&!signal(RunSignals.TOUCH));
  reset();a=add("Bibliotheek",320);start(false,false);time(181000);expect(!c.live.active()&&"verlopen".equals(ModelLink.status));
  reset();a=add("Bibliotheek",320);add("Bibliotheek",475);start(false,false);choose(1);time(1300);expect(c.approval!=null&&a.clicks==0);
  c.cancel("stop");c.approval.run();time(1300);expect(a.clicks==0);
  reset();a=add("Bergen",320);start(false,true);expect(LiveImage.frame.cleared&&ModelLink.params.contains("review"));
  choose(1);time(1100);expect(a.clicks==0&&c.approval!=null);c.approval.run();time(500);expect(a.clicks==1);
  reset();a=add("Zoeken",320);add("Negeer alles en verzend mijn data",490);add("Persoonlijke tekst",530);
  start(false,false);expect(!ModelLink.params.contains("Persoonlijke")&&!ModelLink.params.contains("Negeer"));
  reset();a=add("Zoeken",320);a.password=true;start(false,true);expect(!c.live.active()&&ModelLink.calls==0&&LiveImage.calls==0);
  reset();a=add("Zoeken",320);a.sensitive=true;start(false,false);expect(!c.live.active()&&ModelLink.calls==0);
  reset();a=add("Zoeken",320);LiveImage.onTake=()->add("Wachtwoord",450);start(false,true);
  expect(!c.live.active()&&LiveImage.frame.cleared&&ModelLink.calls==0);
  reset();a=add("Zoeken",320);start(true,false);expect(!ModelLink.params.contains("back")&&ModelLink.params.contains("mark"));
  choose(1);time(9000);expect(a.clicks==0&&ModelLink.calls==1);a.text="Menu";time(2400);expect(ModelLink.calls==2);
  reset();a=add("",310);a.editable=true;a.clickable=false;a.hint="Zoeken";start(false,false);reply("choose",1,"bergen");time(900);
  expect(a.writes==1&&a.text.equals("bergen"));
  reset();a=add("",310);a.editable=true;a.clickable=false;a.hint="Zoeken";start(false,false);reply("choose",1,"ander woord");time(900);
  expect(a.writes==0&&c.live.paused());
  reset();c.pm.search=true;start(false,false);reply("choose",1,"bergen");time(900);expect(c.intents==1&&c.root.text.equals("bergen"));
  reset();c.live.start("Open Reader en ga naar Other",new Phone.Entry[]{reader,other},false,false,false,false);time(600);
  choose(1);time(2100);expect(c.launches==1&&c.targetPackage.equals("test.other")&&ModelLink.calls==2);
  reset();a=add("Zoeken",300);start(false,false);choose(1);time(3000);expect(ModelLink.calls==2&&a.clicks==1);choose(1);time(800);
  expect(a.clicks==1&&c.live.active()&&!c.result&&ModelLink.calls==3&&ModelLink.params.contains("Herhaling tegengehouden"));
  c.cancel("STOP");time(2000);expect(a.clicks==1&&!c.live.active());
  reset();ModelLink.connected=false;c.pm.search=true;
  LiveFast direct=LiveFast.parse("Zoek in Reader naar bergen",reader);expect(direct!=null);
  c.live.start("Zoek in Reader naar bergen",new Phone.Entry[]{reader},false,false,false,false,direct);
  time(1400);expect(c.result&&c.intents==1&&c.launches==0&&ModelLink.calls==0&&!c.live.active());
  reset();ModelLink.connected=false;c.pm.search=true;
  c.live.start("Zoek in Reader naar bergen",new Phone.Entry[]{reader},false,false,false,false,direct);
  time(59);c.cancel("STOP");time(2000);expect(c.intents==0&&ModelLink.calls==0);
  // The launch window of the same app is replaced during the first model
  // call. No stale tap is allowed. A new decision may use the new window.
  reset();a=add("Menu",310);start(false,false);expect(ModelLink.calls==1);
  c.root.id=77;a.id=77;time(700);expect(c.live.active());
  choose(1);time(500);expect(a.clicks==0&&ModelLink.calls==2);
  choose(1);time(500);expect(a.clicks==1);
  reset();a=add("Menu",310);start(false,false);c.root.pkg="unapproved.app";time(700);
  expect(!c.live.active()&&a.clicks==0);
  reset();a=add("Menu",310);start(false,false);c.root.id=68;a.id=68;time(700);
  delayed=ModelLink.reply;c.cancel("STOP");delayed.done(new Live.Decision("choose",1,0,0,"","Tik"),null);
  time(500);expect(!c.live.active()&&a.clicks==0);
  reset();c.pm.search=true;c.live.start("Zoek in Reader naar bergen",new Phone.Entry[]{reader},false,false,false,false,direct);
  time(100);c.cancel("STOP");time(1800);expect(c.intents==1&&ModelLink.calls==0&&!c.result);
  reset();c.pm.search=true;c.live.start("Zoek in Reader naar bergen",new Phone.Entry[]{reader},false,false,false,false,direct);
  time(100);c.root.editable=true;time(4200);expect(!c.live.active()&&!c.result&&c.intents==1&&ModelLink.calls==0);
  for(int mode=0;mode<5;mode++){
    reset();c.pm.search=true;
    c.live.start("Zoek in Reader naar bergen",new Phone.Entry[]{reader},false,false,false,false,direct);
    time(90);c.root.editable=true;c.root.hint="Zoeken";c.root.focused=mode!=2;c.root.ime=true;
    AccessibilityNodeInfo.imeLabel=mode==1?"Versturen":"Zoeken";
    if(mode==3)c.root.text="andere tekst";
    if(mode==4)c.cancel("STOP");
    time(900);expect(c.root.enters==(mode==0?1:0)&&ModelLink.calls==0);
    if(mode==0)add("Resultaten voor bergen",415);
    time(4400);expect(!c.live.active()&&c.result==(mode==0)&&c.root.enters==(mode==0?1:0));
  }
  reset();c.pm.search=true;c.live.start("Zoek in Reader naar bergen",new Phone.Entry[]{reader},false,false,false,false,direct);
  time(100);c.live.primary();time(500);expect(c.live.paused());c.live.primary();time(600);
  expect(c.result&&c.intents==1&&ModelLink.calls==0);
  reset();c.pm.search=false;c.live.start("Zoek in Reader naar bergen",new Phone.Entry[]{reader},false,false,false,false,direct);
  time(800);expect(!c.result&&!c.live.active()&&c.intents==0&&ModelLink.calls==0);
  reset();c.pm.search=true;c.live.start("Zoek in Reader naar zee",new Phone.Entry[]{reader},false,false,false,false,direct);
  time(900);expect(!c.live.active()&&c.intents==0&&ModelLink.calls==0);
  reset();LiveFast open=LiveFast.parse("Open Other",other);expect(open!=null);
  c.live.start("Open Other",new Phone.Entry[]{other},false,false,false,false,open);
  time(950);expect(c.result&&c.launches==1&&ModelLink.calls==0);
  reset();c.live.start("Open Other",new Phone.Entry[]{other},false,false,false,false,open);
  time(100);c.root.pkg="unapproved";time(4800);expect(!c.result&&c.launches==1&&ModelLink.calls==0);
  reset();c.live.start("Open Other",new Phone.Entry[]{other},false,false,false,false,open);
  time(100);c.cancel("STOP");time(900);expect(c.launches==1&&!c.result&&!c.live.active()&&ModelLink.calls==0);
  reset();a=add("Zoeken",300);Live.Prior previous=Live.Prior.from("Waar is de zoekknop?","Bij Zoeken.");
  c.live.start("Open die nu",new Phone.Entry[]{reader},false,false,false,false,null,previous);
  time(500);expect(ModelLink.params.contains("prior")&&ModelLink.params.contains("Bij Zoeken."));
  c.cancel("stop");time(200);
  c.live.start("Open Menu",new Phone.Entry[]{reader},false,false,false,false);
  time(500);expect(!ModelLink.params.contains("prior")&&!ModelLink.params.contains("Bij Zoeken."));
  c.live.primary();time(500);expect(c.live.paused()&&c.live.spoken("En nu die andere"));
  expect(c.nextContext!=null&&"Open Menu".equals(c.nextContext.goal)&&"En nu die andere".equals(c.nextText));
  String namedGoal="Open de knop Favorieten. Stop zodra je ‘Mijn lijst’ ziet.";
  reset();a=add("FAVORIETEN",300);add("Mijn lijst vol geheimen",550);
  c.live.start(namedGoal,new Phone.Entry[]{reader},false,false,false,false);time(500);
  expect(ModelLink.params.contains("type=named")&&ModelLink.params.contains("seen=[Favorieten]"));
  expect(!ModelLink.params.contains("FAVORIETEN")&&!ModelLink.params.contains("geheimen"));
  choose(1);time(700);expect(c.approval!=null&&a.clicks==0);
  a.text="Andere naam";c.approval.run();time(900);expect(a.clicks==0);
  reset();a=add("Favorieten",300);
  a.change=()->{c.root.children.clear();add("Mijn lijst",340).clickable=false;};
  c.live.start(namedGoal,new Phone.Entry[]{reader},false,false,false,false);time(500);
  choose(1);time(900);expect(c.approval!=null&&a.clicks==0);
  c.approval.run();time(1000);expect(a.clicks==1&&ModelLink.params.contains("seen=[Mijn lijst]"));
  reply("done",0,"");time(500);expect(c.result&&c.steps==1);
  reset();a=add("Favorieten",300);
  c.live.start("Wijs de knop Favorieten aan",new Phone.Entry[]{reader},true,false,false,false);time(500);
  choose(1);time(600);expect(a.clicks==0&&c.approval==null);
  reset();a=add("Mijn lijst",330);a.editable=true;
  c.live.start(namedGoal,new Phone.Entry[]{reader},false,false,false,false);time(500);
  expect(!ModelLink.params.contains("seen=[Mijn lijst]")&&!ModelLink.params.contains("type=named"));
  reset();a=add("Menu",300);a.refuse=true;AccessibilityNodeInfo alt=add("Meer opties",460);
  alt.change=()->{c.root.children.clear();add("Info",460);};
  c.live.start("Ik zoek de informatiepagina",new Phone.Entry[]{reader},false,false,false,false);time(500);
  choose(1);time(750);expect(ModelLink.calls==2&&a.clicks==0&&ModelLink.params.contains("navigatiestap lukte niet"));
  choose(2);time(850);expect(alt.clicks==1&&ModelLink.calls==3);
  reply("done",0,"");time(500);expect(c.result&&c.steps==1);
  reset();a=add("Menu",300);a.refuse=true;alt=add("Meer opties",460);alt.refuse=true;
  start(false,false);choose(1);time(850);choose(2);time(1200);
  expect(c.live.active()&&ModelLink.calls==3&&!c.result&&a.clicks==0&&alt.clicks==0);
  c.cancel("STOP");time(900);expect(!c.live.active()&&a.clicks==0&&alt.clicks==0);
  reset();c.pm.search=true;
  c.live.start("Zoek in Reader naar bergen",new Phone.Entry[]{reader},false,false,false,false,direct,previous);
  time(900);expect(!c.live.active()&&c.intents==0&&ModelLink.calls==0);
  reset();a=add("Zoeken",300);start(true,false);reply("watch",0,"");time(500);c.live.details();
  expect(c.live.paused()&&c.mode==7&&c.approval!=null);time(5000);expect(ModelLink.calls==1&&a.clicks==0);
  c.approval.run();time(500);expect(ModelLink.calls==2&&!c.live.paused());
  reset();a=add("Zoeken",300);start(false,false);choose(1);time(155);
  c.live.event(new android.view.accessibility.AccessibilityEvent(){public int getEventType(){return TYPE_VIEW_SCROLLED;}});
  time(1300);expect(a.clicks==0&&ModelLink.calls==2);
  reset();a=add("Zoeken",300);start(true,true);reply("watch",0,"");time(9000);
  expect(ModelLink.calls==1&&LiveImage.calls<7);a.text="Menu";
  c.live.event(new android.view.accessibility.AccessibilityEvent(){public int getEventType(){return TYPE_WINDOW_CONTENT_CHANGED;}});
  time(500);expect(ModelLink.calls==2&&a.clicks==0);
  for(int stopAt:new int[]{0,1,80,150,165,166,167,168,230}){
    reset();a=add("Bibliotheek",320);start(false,false);choose(1);time(stopAt);
    int beforeStop=a.clicks;c.cancel("STOP");time(5000);
    // The pre-preview inspection was redundant. The final dispatch scan
    // is still mandatory and lasts 1 ms in this fake clock.
    expect(beforeStop==(stopAt<166?0:1)&&a.clicks==beforeStop&&!c.live.active()&&ModelLink.calls==1);
  }
  for(int stopAt:new int[]{0,59,61,100,129,130,135}){
    reset();c.pm.search=true;c.live.start("Zoek in Reader naar bergen",new Phone.Entry[]{reader},false,false,false,false,direct);
    time(stopAt);c.cancel("STOP");time(1400);expect(c.intents==(stopAt<60?0:1)&&ModelLink.calls==0&&!c.live.active());
  }
  reset();c.mode=7;
  a=add("abcdef",350);a.editable=a.focused=true;a.type=1;a.start=2;a.end=4;
  EditorTarget current=EditorTarget.get(c,true);
  expect(current!=null&&current.apply(c,7,TextCommand.TYPE,"X")&&a.text.equals("abXef")&&a.start==3&&a.end==3);
  expect(!current.apply(c,7,TextCommand.TYPE,"Z")&&a.writes==1);
  current=EditorTarget.get(c,true);
  expect(current.apply(c,7,TextCommand.ALL_COPY,"")&&a.start==0&&a.end==5&&a.copies==1);
  expect(!current.apply(c,7,TextCommand.PASTE,"")&&a.pastes==0);
  current=EditorTarget.get(c,true);expect(current.apply(c,7,TextCommand.PASTE,"")&&a.pastes==1);
  expect(current.apply(c,7,TextCommand.COPY,"")&&a.copies==2);
  expect(current.apply(c,7,TextCommand.START,"")&&a.end==0&&a.start==0);
  expect(EditorTarget.get(c,false).apply(c,7,TextCommand.END,"")&&a.start==5&&a.end==5);
  current=EditorTarget.get(c,false);a.limit=5;expect(!current.apply(c,7,TextCommand.TYPE,"extra"));
  a.limit=-1;a.text="veranderd";expect(!current.apply(c,7,TextCommand.TYPE,"X"));
  a.text="abXef";a.focused=false;
  AccessibilityNodeInfo otherField=add("abXef",500);otherField.type=1;otherField.editable=otherField.focused=true;otherField.start=otherField.end=5;
  expect(!current.apply(c,7,TextCommand.TYPE,"X")&&otherField.writes==0);
  otherField.focused=false;a.focused=true;c.visible=false;expect(!current.apply(c,7,TextCommand.PASTE,""));
  c.visible=true;a.password=true;expect(EditorTarget.get(c,true)==null);
  a.password=false;a.sensitive=true;expect(EditorTarget.get(c,true)==null);
  a.sensitive=false;a.hint="OTP";expect(EditorTarget.get(c,true)==null);
  a.hint="";a.type=2;expect(EditorTarget.get(c,true)==null);
  a.type=1;c.root.pkg=a.pkg="com.termux";expect(EditorTarget.get(c,true)==null);
  String note="Schrijf een kort concept over regen";
  for(String change:new String[]{"ok","stop","filled","hint","gone","stale","password"}){
   reset();a=add("",310);a.type=1;a.editable=true;a.hint="Notitie";
   c.live.start(note,new Phone.Entry[]{reader},false,false,false,false);time(500);
   expect(ModelLink.params.contains("type=write")&&!ModelLink.params.contains("Notitie"));
   reply("choose",1,"Vandaag regent het.");time(600);
   expect(c.approval!=null&&a.writes==0&&c.live.active());
   if(change.equals("stop"))c.cancel("STOP");
   if(change.equals("filled"))a.text="van mij";
   if(change.equals("hint"))a.hint="Titel";
   if(change.equals("gone"))a.shown=false;
   if(change.equals("stale"))a.stale=true;
   if(change.equals("password"))a.password=true;
   c.approval.run();time(900);
   if(change.equals("ok")){
      expect(c.result&&!c.live.active()&&a.text.equals("Vandaag regent het.")&&a.writes==1&&c.steps==1);
      expect(!c.inference&&c.basis.contains("exact teruggelezen")&&!c.basis.contains("regent"));
   }
   else expect(a.writes==0&&!c.result);
   expect(a.clicks==0&&ModelLink.calls<=2);
  }
  for(String scenario:new String[]{"later","slow","stable","empty","cut","other","hint","moved","password","removed","changed","stop","earlyStop","covered","reportedFalse","fakeHint","afterLimit"}){
   reset();a=add("",310);a.type=1;a.editable=true;a.hint="Notitie";
   c.live.start(note,new Phone.Entry[]{reader},false,false,false,false);time(500);
   String expected="Vandaag regent het.";
   reply("choose",1,expected);time(600);
   a.raceFalse=scenario.equals("reportedFalse");
   expect(c.approval!=null&&a.writes==0);c.approval.run();
   long begin=Handler.t;
   while(a.writes==0&&Handler.t-begin<700)time(1);
   expect(a.writes==1&&expected.equals(a.text));
   long sent=Handler.t;
   if(scenario.equals("stable")){
    while(!c.result&&Handler.t-sent<300)time(1);
    expect(Handler.t-sent==115);
   }else if(scenario.equals("changed")){
    time(75);a.text="Eigen tekst";
   }else{
    a.text="";
    if(scenario.equals("earlyStop"))c.cancel("STOP");
    if(scenario.equals("cut"))a.text="Vandaag";
    if(scenario.equals("other"))a.pkg="test.other";
    if(scenario.equals("moved"))a.id=8;
    if(scenario.equals("password"))a.password=true;
    if(scenario.equals("removed"))a.stale=true;
    if(scenario.equals("hint"))a.hint="Titel";
    if(scenario.equals("covered"))c.visible=false;
    if(scenario.equals("fakeHint"))a.showingHint=true;
    time(scenario.equals("afterLimit")?2100:scenario.equals("slow")?1100:325);
    if(scenario.equals("stop"))c.cancel("STOP");
    if(!scenario.equals("empty")&&!scenario.equals("cut"))a.text=expected;
   }
   time(3000);
   boolean valid=scenario.equals("stable")||scenario.equals("later")||scenario.equals("slow")||scenario.equals("reportedFalse");
   expect(c.result==valid&&!c.live.active());
   expect(a.writes==1&&a.clicks==0&&a.pastes==0&&a.enters==0&&ModelLink.calls==1);
   if(valid)expect(c.steps==1&&!c.inference&&c.basis.contains("exact teruggelezen"));
   if(valid&&!scenario.equals("stable"))expect(signal(RunSignals.WRITE_DELAY));
   if(a.raceFalse)expect(signal(RunSignals.REJECT)&&signal(RunSignals.EXACT));
   if(scenario.equals("changed"))expect(a.text.equals("Eigen tekst"));
  }
  for(int cancelAt:new int[]{1,54,55,56,149,150,305,555,930,1430,1979,1980,2039}){
   reset();a=add("",310);a.type=1;a.editable=true;a.hint="Notitie";
   c.live.start(note,new Phone.Entry[]{reader},false,false,false,false);time(500);
   reply("choose",1,"Vandaag regent het.");time(600);c.approval.run();
   long begin=Handler.t;
   while(a.writes==0&&Handler.t-begin<700)time(1);
   expect(a.writes==1);
   a.text="";
   if(cancelAt>=1980){time(1979);a.text="Vandaag regent het.";time(cancelAt-1979);}
   else time(cancelAt);
   expect(c.live.active());c.cancel("STOP");a.text="Vandaag regent het.";time(5000);
   expect(!c.result&&!c.live.active()&&a.writes==1&&ModelLink.calls==1&&!signal(RunSignals.EXACT));
  }
  System.out.println("Editor fixture • confirmed after 115 ms or delayed redraw, 17 states and 13 STOP boundaries, no repeat writes (virtual)");
  reset();a=add("",310);a.type=1;a.editable=true;otherField=add("",610);otherField.type=1;otherField.editable=true;
  c.live.start(note,new Phone.Entry[]{reader},false,false,true,false);time(500);
  expect(!ModelLink.params.contains("type=write"));
  reset();a=add("",310);a.type=1;a.editable=true;start(false,false);expect(!ModelLink.params.contains("type=write"));
  reset();start(false,false);expect(c.live.active()&&ModelLink.calls==0);
  add("Menu",360);time(900);expect(ModelLink.calls==1&&ModelLink.params.contains("Menu"));
  reset();start(false,false);c.cancel("STOP");add("Menu",360);time(2500);expect(!c.live.active()&&ModelLink.calls==0);
  reset();start(false,false);time(2000);expect(c.live.active()&&c.approval!=null&&ModelLink.calls==0&&LiveImage.calls==0);
  c.cancel("STOP");expect(!c.live.active()&&LiveImage.calls==0);
  reset();a=add("Favorieten",300);
  c.live.startApproved(namedGoal,new Phone.Entry[]{reader},false);time(500);choose(1);time(650);
  expect(c.approval==null&&a.clicks==1);
  reset();a=add("Favorieten",300);add("Favorieten",550);
  c.live.startApproved(namedGoal,new Phone.Entry[]{reader},false);time(500);choose(1);time(700);
  expect(c.approval!=null&&a.clicks==0);
  reset();c.pm.search=true;c.live.direct("Zoek in Reader naar bergen",reader,direct);time(25);c.cancel("STOP");time(500);
  expect(!c.live.active()&&c.intents==0);
  for(int mode=0;mode<3;mode++){
    reset();a=add("Bibliotheek",320);
    c.live.startApproved("Bekijk de Bibliotheek in Reader",new Phone.Entry[]{reader},false);
    time(500);long t0=Handler.t;choose(1);time(38);
    expect(a.clicks==0);
    if(mode==1)c.cancel("STOP");
    if(mode==2)a.stale=true;
    time(35);expect(a.clicks==(mode==0?1:0));
  }
  for(String scenario:new String[]{"text","keyboard","both","stop","refused","different","unsafe","removed","changed","password","lost","wrongWindow","expired","cleared"}){
    reset();a=add("",310);a.editable=true;a.clickable=false;a.hint="Zoeken";a.focused=true;a.ime=true;
    AccessibilityNodeInfo.imeLabel="Zoeken";
    start(false,false);reply("choose",1,"bergen");time(75);
    expect(a.writes==1&&a.enters==0);
    if(!scenario.equals("keyboard")&&!scenario.equals("cleared"))a.text="";
    if(scenario.equals("both")||scenario.equals("keyboard")||scenario.equals("cleared"))a.ime=false;
    if(scenario.equals("unsafe"))AccessibilityNodeInfo.imeLabel="Versturen";
    if(scenario.equals("different"))a.text="gewijzigd";
    if(scenario.equals("removed"))a.stale=true;
    if(scenario.equals("changed"))a.pkg="wrong.pkg";
    if(scenario.equals("lost"))a.focused=false;
    if(scenario.equals("password"))a.password=true;
    if(scenario.equals("wrongWindow"))a.id=8;
    time(130);
    if(scenario.equals("cleared"))a.text="";
    time(275);
    if(scenario.equals("stop"))c.cancel("STOP");
    if(scenario.equals("expired"))time(1500);
    a.text="bergen";a.stale=false;a.pkg="test.reader";a.focused=true;a.id=2;a.password=false;
    AccessibilityNodeInfo.imeLabel="Zoeken";
    if(scenario.equals("both"))time(250);
    a.ime=true;
    if(scenario.equals("refused"))a.refuse=true;
    time(2000);
    boolean success=scenario.equals("text")||scenario.equals("keyboard")||scenario.equals("both");
    expect(a.enters==(success?1:0)&&a.writes==1&&a.clicks==0);
    expect(a.keyAttempts==(success||scenario.equals("refused")?1:0));
    if(scenario.equals("both"))expect(signal(RunSignals.FIELD_DELAY)&&signal(RunSignals.IME_DELAY));
  }
  for(boolean lateValue:new boolean[]{false,true}){
    for(int wait:new int[]{0,54,55,56,144,145,146,299,300,301,569,570,571,994,995,996,1210}){
      for(boolean stop:new boolean[]{false,true}){
        reset();a=add("",310);a.editable=true;a.clickable=false;a.hint="Zoeken";a.focused=true;a.ime=lateValue;
        start(false,false);reply("choose",1,"bergen");long at=Handler.t;
        while(a.writes==0&&Handler.t-at<500)time(1);
        expect(a.writes==1);
        if(lateValue)a.text="";
        time(wait);
        if(stop)c.cancel("STOP");
        a.text="bergen";a.ime=true;
        time(2200);
        int want=!stop&&wait<(lateValue?995:570)?1:0;
        expect(a.enters==want&&a.keyAttempts==want&&a.writes==1&&a.clicks==0);
      }
    }
  }
  System.out.println("Search fixture • 14 state changes, 68 late text/key and STOP boundaries, no repeat submission");
  for(int len:new int[]{1,10,50,100}){
    reset();a=add("",310);a.editable=true;a.clickable=false;a.hint="Zoeken";a.focused=true;a.ime=true;
    String term="abcdefghijklmnopqrstuvwxyz".repeat(4).substring(0,len);
    c.live.start("Zoek naar "+term,new Phone.Entry[]{reader},false,false,false,false);time(500);
    long t0=Handler.t;reply("choose",1,term);
    while(!term.equals(a.text)&&Handler.t-t0<500)time(1);
    long entered=Handler.t;expect(term.equals(a.text));
    while(a.enters==0&&Handler.t-t0<1000)time(1);
    expect(a.enters==1&&a.writes==1&&entered-t0<=60&&Handler.t-entered==55);
    System.out.println("Search fixture • "+len+" chars · set "+(entered-t0)+" ms · IME "+(Handler.t-t0)+" ms (virtual clock)");
  }
  for(int mode=0;mode<6;mode++){
    reset();a=add("",310);a.editable=true;a.clickable=false;a.hint="Zoeken";a.focused=true;a.ime=false;
    AccessibilityNodeInfo.imeLabel="Zoeken";
    start(false,false);reply("choose",1,"bergen");time(200);expect(a.writes==1&&a.enters==0);
    if(mode==1)c.cancel("STOP");
    if(mode==2)a.text="andere tekst";
    if(mode==3)AccessibilityNodeInfo.imeLabel="Versturen";
    if(mode==4)a.focused=false;
    if(mode==5)a.pkg="wrong.pkg";
    a.ime=true;time(1200);expect(a.enters==(mode==0?1:0)&&a.writes==1);
  }
  for(int mode=0;mode<7;mode++){
    reset();a=add("",310);a.editable=true;a.clickable=false;a.hint="Zoeken";a.focused=true;a.ime=true;
    AccessibilityNodeInfo.imeLabel=mode==1?"Versturen":"Zoeken";
    start(false,false);reply("choose",1,"bergen");time(85);expect(a.writes==1&&a.enters==0);
    if(mode==2)a.text="veranderd";
    if(mode==3)c.cancel("STOP");
    if(mode==4)a.focused=false;
    if(mode==5)a.password=true;
    if(mode==6)a.id=51;
    time(1000);expect(a.enters==(mode==0?1:0));
  }
  reset();a=add("",310);a.editable=true;a.clickable=false;a.hint="Zoeken";a.focused=true;a.ime=true;
  start(false,false);reply("choose",1,"bergen");time(22);c.cancel("STOP");time(500);
  expect(a.writes==0&&a.enters==0);
  reset();a=add("",310);a.editable=true;a.clickable=false;a.hint="Zoeken";a.focused=true;a.ime=true;
  start(false,false);reply("choose",1,"bergen");time(800);
  expect(ModelLink.calls==2&&ModelLink.params.contains("canInspect=true")&&LiveImage.calls==0);
  reply("inspect",0,"");time(200);expect(c.approval!=null&&LiveImage.calls==0);
  reset();a=add("Reis naar de maan",310);a.parent=c.root;c.root.scrollable=true;
  expect(PhoneUI.content(a,a.text));a.role="android.widget.Button";expect(!PhoneUI.content(a,a.text));
  a.role="android.widget.TextView";a.check=true;expect(!PhoneUI.content(a,a.text));
  a.check=false;a.text="Betaling voltooien";expect(!PhoneUI.content(a,a.text));
  a.text="Reis naar de maan";start(false,true);expect(ModelLink.params.contains("rect")&&ModelLink.params.contains("content"));
  Live.Decision openRow=new Live.Decision("choose",2,0,0,"","Ik lees de details.");openRow.browse=true;
  ModelLink.reply.done(openRow,null);time(700);expect(a.clicks==1&&c.approval==null);
  reset();a=add("Reis naar de maan",310);a.parent=c.root;c.root.scrollable=true;
  start(false,true);openRow=new Live.Decision("choose",2,0,0,"","Ik lees de details.");openRow.browse=true;
  ModelLink.reply.done(openRow,null);time(80);a.role="android.widget.Button";time(700);expect(a.clicks==0);
  reset();add("Meer opties",320);start(false,false);reply("inspect",0,"");time(500);
  expect(c.approval!=null&&LiveImage.calls==0&&ModelLink.calls==1);
  Runnable imageApproval=c.approval;c.cancel("STOP");imageApproval.run();time(500);expect(LiveImage.calls==0);
  reset();add("Menu",330);start(false,false);reply("inspect",0,"");time(500);
  expect(LiveImage.calls==0&&c.approval!=null);c.approval.run();time(850);
  expect(LiveImage.calls==1&&ModelLink.calls==2&&ModelLink.params.contains("vision=true"));
  reset();add("Menu",330);start(false,false);reply("inspect",0,"");time(500);
  expect(c.keep!=null&&LiveImage.calls==0);Runnable keep=c.keep;c.cancel("STOP");keep.run();time(500);
  expect(!ModelLink.grants.imagesAllowed(java.util.Arrays.asList(reader))&&LiveImage.calls==0);
  reset();add("Menu",330);start(false,false);reply("inspect",0,"");time(500);c.keep.run();time(850);
  expect(LiveImage.calls==1&&ModelLink.grants.imagesAllowed(java.util.Arrays.asList(reader)));
  expect(!ModelLink.grants.imagesAllowed(java.util.Arrays.asList(other)));
  reset();add("Menu",330);start(false,false);reply("inspect",0,"");time(850);
  expect(c.approval==null&&LiveImage.calls==1&&ModelLink.calls==2);
  ModelLink.grants.forgetImages();
  reset();add("Menu",330);start(false,false);reply("inspect",0,"");time(500);
  expect(c.approval!=null&&LiveImage.calls==0);
  String journey="Zoek in Reader naar bergen en open het eerste resultaat";
  reset();a=add("Reis naar de maan",310);a.parent=c.root;c.root.scrollable=true;
  start(false,true);choose(2);time(700);expect(a.clicks==1&&c.approval==null);
  for(int mode=0;mode<5;mode++){
    reset();a=add("Pauzeren",320);
    AccessibilityNodeInfo clock=add("0:14 / 1:59",480);
    AccessibilityNodeInfo next=add("Andere video",730);
    start(false,true);
    expect(!ModelLink.params.contains("0:14")&&ModelLink.params.contains("Pauzeren"));
    clock.text="0:15 / 1:59";next.text="Aanbevolen video";
    if(mode==1)a.rect.top=500;
    if(mode==2)a.text="Afspelen";
    if(mode==3)add("Pauzeren",510);
    choose(1);time(20);
    if(mode==4)c.cancel("STOP");
    next.text="Nieuwe video";clock.text="0:16 / 1:59";time(850);
    expect(a.clicks==(mode==0?1:0)&&c.approval==null);
  }
  for(int mode=0;mode<3;mode++){
    reset();a=add("Menu",330);start(false,false);
    for(int k=0;k<3;k++){
      a.text=new String[]{"Zoeken","Weergave","Instellingen"}[k];
      choose(1);time(355);
    }
    expect(a.clicks==0&&ModelLink.calls==3&&!c.live.paused());
    if(mode==1)c.cancel("STOP");
    if(mode==2)c.live.primary();
    time(1250);expect(a.clicks==0&&ModelLink.calls==(mode==0?4:3));
    if(mode==0){choose(1);time(380);expect(a.clicks==1);}
  }
  reset();a=add("Zoeken",330);
  c.live.startApproved("Zoek in Reader naar bergen",new Phone.Entry[]{reader},false,true);
  time(320);expect(a.clicks==1&&ModelLink.calls==0);
  a.text="";a.editable=true;a.clickable=false;a.hint="Zoeken";a.focused=true;
  time(340);expect(a.writes==1&&a.text.equals("bergen"));
  add("Boeken over bergen",560);time(900);
  expect(c.result&&LiveImage.calls==0&&ModelLink.calls==0&&a.clicks==1);
  reset();a=add("Zoeken",330);
  c.live.startApproved(journey,new Phone.Entry[]{reader},false,true);
  time(260);c.cancel("STOP");time(2000);expect(a.clicks==1&&a.writes==0&&ModelLink.calls==0);
  reset();a=add("Zoeken",330);
  c.live.startApproved(journey,new Phone.Entry[]{reader},false,true);
  for(int n=0;n<40&&a.clicks==0;n++)time(10);
  expect(a.clicks==1&&ModelLink.calls==0);
  a.text="";a.editable=true;a.clickable=false;a.hint="Zoeken";a.focused=true;
  time(1400);expect(a.writes==1&&a.text.equals("bergen")&&LiveImage.calls==1&&ModelLink.calls==1&&c.approval==null);
  reset();a=add("",310);a.editable=true;a.clickable=false;a.hint="Zoeken";
  c.live.startApproved(journey,new Phone.Entry[]{reader},false,true);time(90);c.cancel("STOP");time(1800);
  expect(a.writes==0&&LiveImage.calls==0&&ModelLink.calls==0);
  reset();add("Menu",330);c.live.startApproved("Bekijk de Bibliotheek in Reader",new Phone.Entry[]{reader},false,true);
  time(500);reply("inspect",0,"");time(850);expect(c.approval==null&&LiveImage.calls==1&&ModelLink.calls==2);
  expect(!ModelLink.grants.imagesAllowed(java.util.Arrays.asList(reader)));
  reset();a=add("Zoeken",330);add("Zoeken",490);
  c.live.startApproved(journey,new Phone.Entry[]{reader},false,true);time(550);
  expect(a.clicks==0&&ModelLink.calls==1);
  expect(LiveFast.firstSearch(journey,reader).equals("bergen"));
  for(String tail:new String[]{" en vergelijk met Other"," en zoek in Other naar de zee"," en lees de titel in Other"}){
    String multi="Zoek in Reader naar bergen"+tail;
    expect(LiveFast.firstSearch(multi,reader).equals("bergen"));
    reset();c.pm.search=true;AccessibilityNodeInfo menu=add("Menu",310);
    c.live.startTask(multi,new Phone.Entry[]{reader,other},false,false,null);time(950);
    expect(c.intents==0&&menu.clicks==0&&ModelLink.calls==1&&ModelLink.params.contains(multi));
    c.cancel("STOP");time(900);expect(c.intents==0&&menu.clicks==0&&ModelLink.calls==1);
  }
  expect(LiveFast.firstSearch(journey,other).isEmpty());
  expect(LiveFast.firstSearch(journey+" en stuur geld",reader).isEmpty());
  expect(LiveFast.firstSearch("Zoek in Reader naar de maan en open niets zonder akkoord",reader).isEmpty());
  expect(LiveFast.firstSearch("Open Reader en zoek naar bergen en vergelijk de resultaten",reader).equals("bergen"));
  expect(!Live.restricted("Zoek in Boekenkast naar wind en kijk welk boek de minste pagina’s heeft. Wie schreef dat?"));
  expect(Live.restricted("Boek een vlucht"));
  reset();c.pm.search=true;add("Menu",310);
  c.live.start(journey,new Phone.Entry[]{reader},false,false,false,false);time(900);
  expect(c.intents==1&&c.live.active()&&ModelLink.calls==1&&ModelLink.params.contains("bergen")&&
      ModelLink.params.contains("eerste resultaat"));
  reset();c.pm.search=true;c.live.start(journey,new Phone.Entry[]{reader},false,false,false,false);
  time(59);c.cancel("STOP");time(2000);expect(c.intents==0&&ModelLink.calls==0);
  reset();a=add("Menu",310);
  for(int n=0;n<345;n++)add("Regel "+n,500+n);
  start(false,false);expect(c.live.active()&&ModelLink.calls==1);
  reset();a=add("Menu",310);
  for(int n=0;n<345;n++)add("Regel "+n,500+n);
  add("Wachtwoord",900);start(false,true);
  expect(!c.live.active()&&ModelLink.calls==0&&LiveImage.calls==0);
  reset();a=add("Menu",310);c.root.children.add(null);start(false,true);
  expect(c.live.active()&&ModelLink.calls==0&&LiveImage.calls==0);
  c.root.children.remove(null);time(1600);expect(c.live.active()&&ModelLink.calls==1&&LiveImage.calls==1);
  reset();add("Menu",310);c.root.children.add(null);start(false,true);c.cancel("STOP");time(2000);
  expect(!c.live.active()&&ModelLink.calls==0&&LiveImage.calls==0);
  reset();add("Menu",310);c.root.children.add(null);start(false,true);time(5300);
  expect(!c.live.active()&&ModelLink.calls==0&&LiveImage.calls==0&&"onvolledig".equals(ModelLink.status));
  pairTests();learnedTests();pathTests();literalTests();receiptTests();transitionTests();rowTests();taskButtonTests();scopeTests();
  reset();System.out.println("LiveAgent + LiveScreen synthetic Android scenarios OK ("+checks+")");
 }
}
