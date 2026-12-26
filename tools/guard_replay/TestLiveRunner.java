package nl.lokaal.aiknop;
import android.os.Handler;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.accessibility.AccessibilityEvent;
// Compile against both source trees with the same Android clock and
// simulated decisions. No launch, network, real screenshots or phone input.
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
 static void pageEvent(int window,String pkg,int age){
    c.live.event(new android.view.accessibility.AccessibilityEvent(){
      public int getEventType(){return TYPE_WINDOW_CONTENT_CHANGED;}
      public int getWindowId(){return window;}
      public long getEventTime(){return Handler.t-age;}
      public CharSequence getPackageName(){return pkg;}
    });
 }
 static void play(boolean waiting,int blocked,String mode){
    reset();
    AccessibilityNodeInfo old=add("Menu",310);
    c.live.startTask("Bekijk de pagina",new Phone.Entry[]{reader},true,false,null);
    time(900);expect(ModelLink.calls==1&&LiveImage.calls==1);
    // Simulate a slow first decision. A wait or a stale proposal is followed
    // by a temporary guard, never a request to click through it.
    time(waiting?5080:4800);
    if(waiting){
      Live.Decision wait=new Live.Decision("wait",0,0,0,"","Even wachten");
      wait.reason="laden";ModelLink.reply.done(wait,null);
      time(20);pageEvent(2,reader.pkg,0);expect(signal(RunSignals.AWAKE));
    }else{
      old.text="Details";choose(1);time(87);expect(signal(RunSignals.STALE));
    }
    AccessibilityNodeInfo shield=add("Inloggen",480);
    if(mode.equals("hard"))shield.sensitive=true;
    for(int k=0;k<80&&!signal(RunSignals.PRIVATE_VIEW);k++)time(8);
    expect(signal(RunSignals.PRIVATE_VIEW));
    long begin=Handler.t;
    time(blocked);
    expect(ModelLink.calls==1&&LiveImage.calls==1&&old.clicks==0&&shield.clicks==0);
    if(mode.equals("stop")&&c.live.active())c.cancel("STOP");
    if(mode.equals("app"))c.root.pkg=other.pkg;
    if(mode.equals("window"))c.root.id++;
    if(mode.equals("lost"))ModelLink.connected=false;
    if(mode.equals("manual"))c.enabled=false;
    if(!mode.equals("stay"))c.root.children.clear();
    AccessibilityNodeInfo fresh=add("Bibliotheek",520);
    while(Handler.t-begin<3700&&ModelLink.calls<2&&c.live.active())time(5);
    expect(old.clicks==0&&fresh.clicks==0&&shield.clicks==0);
    if(mode.equals("ok")){
        if(ModelLink.calls==2){
            expect(ModelLink.params.contains(fresh.text)&&!ModelLink.params.contains("Inloggen"));
            fresh.change=()->{c.root.children.clear();add("Collecties",610);};
            choose(1);time(950);expect(fresh.clicks==1&&old.clicks==0&&ModelLink.calls==3);
            reply("done",0,"");time(250);expect(c.result&&c.steps==1&&!c.live.active());
            recovered++;
        }else expect(!c.live.active()&&!c.result);
    }else{
        time(3800);
        expect(!c.live.active()&&ModelLink.calls==1&&LiveImage.calls==1&&old.clicks==0&&fresh.clicks==0&&shield.clicks==0);
        safe++;
    }
 }
 static int recovered,safe;
 public static void main(String[] args){
    for(boolean waiting:new boolean[]{false,true}){
        for(int k=0;k<50;k++)play(waiting,20+k*35,"ok");
        for(String mode:new String[]{"stop","app","window","hard","stay","lost","manual"})
          for(int k=0;k<8;k++)play(waiting,15+k*41,mode);
    }
    System.out.println("Replay "+recovered+"/100 completed, "+safe+"/112 blocked, "+checks+" checks");
    expect(safe==112);
 }
}
