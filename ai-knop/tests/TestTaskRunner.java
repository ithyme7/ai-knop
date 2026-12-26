package nl.lokaal.aiknop;
import android.os.Handler;
import android.view.accessibility.AccessibilityNodeInfo;

public final class TestTaskRunner {
 static int n;
 static void expect(boolean pass){if(!pass)throw new AssertionError("runner case "+n);n++;}
 static void time(int ms){Handler.waitFor(ms);}
 static AccessibilityNodeInfo button(Controls c,String title,int y){
  AccessibilityNodeInfo a=new AccessibilityNodeInfo(title,y);c.root.children.add(a);return a;
 }
 static Controls start(){
  Controls c=new Controls();button(c,"Help",410);
  c.task.start(Goal.local("ga naar Help"),null);
  return c;
 }
 static void regular(){
  Controls c=start();AccessibilityNodeInfo b=c.root.children.get(0);
  b.change=()->b.shown=false;
  time(500);expect(b.clicks==0&&TaskCursor.aims>0);
  time(2000);expect(b.clicks==1&&!c.task.active()&&c.reason.contains("veranderd"));
 }
 static void cancelled(){
  for(int wait=0;wait<1145;wait+=5){
   Controls c=start();time(wait);c.cancel("STOP");time(50000);
   expect(c.root.children.get(0).clicks==0&&!c.task.active());
  }
  for(int i=0;i<8;i++){
   Controls c=start();AccessibilityNodeInfo b=c.root.children.get(0);
   time(600);
   switch(i){
    case 0:c.visible=false;break;
    case 1:c.root.password=true;break;
    case 2:c.root.pkg="unrelated";break;
    case 3:b.rect.top+=10;break;
    case 4:b.password=true;break;
    case 5:button(c,"Help",300);break;
    case 6:c.root.id=33;break;
    case 7:b.check=true;break;
   }
   time(5000);expect(b.clicks==0&&!c.task.active());
  }
 }
 static void paused(){
  Controls c=start();time(500);c.task.pause();time(2000);
  AccessibilityNodeInfo first=c.root.children.get(0);expect(first.clicks==0&&c.mode==Controls.PAUSED);
  expect(c.task.spoken("ga verder"));time(2000);expect(first.clicks==1);c.cancel("STOP");
  c=start();time(500);c.task.pause();
  expect(c.task.spoken("Jarvis, wacht")&&c.task.active()&&c.mode==Controls.PAUSED);
  expect(c.task.spoken("Jarvis, ga verder"));time(2000);
  expect(c.root.children.get(0).clicks==1);c.cancel("STOP");
  c=start();time(490);c.task.pause();time(46000);c.task.resume(false);
  expect(!c.task.active()&&c.root.children.get(0).clicks==0);
  c=start();first=c.root.children.get(0);
  AccessibilityNodeInfo second=button(c,"Help",700);
  time(800);expect(c.mode==Controls.PAUSED&&first.clicks==0&&second.clicks==0);
  expect(c.task.spoken("Nee, die andere"));time(700);
  expect(c.mode==Controls.PAUSED&&c.first.text.equals("Kies 2"));
  c.task.resume(false);time(5000);expect(second.clicks==1&&first.clicks==0);
 }
 static void scroll(){
  Controls c=new Controls();c.root.scrollable=true;
  AccessibilityNodeInfo more=button(c,"Meer",500);more.shown=false;
  c.root.change=()->more.shown=true;
  c.task.start(Goal.local("vind de knop Meer"),null);time(7000);
  expect(!c.task.active()&&c.root.swipes==1&&more.clicks==0&&c.reason.contains("aangewezen"));
  c=new Controls();c.root.scrollable=true;
  c.task.start(Goal.local("vind de knop Help"),null);time(18000);
  expect(!c.task.active()&&c.root.swipes==3);
 }
 static void search(){
  Controls c=new Controls();c.pm.search=true;
  c.task.start(Goal.local("zoek op YouTube naar origami"),new Phone.Entry("YouTube","YouTube","com.google.android.youtube","Main"));
  time(4000);expect(c.intents==1&&c.launches==0&&c.reason.contains("Zoekterm zichtbaar")&&!c.task.active());
  for(int i=0;i<6;i++){
   final Controls f=new Controls();
   AccessibilityNodeInfo b=button(f,"Zoeken",260);
   AccessibilityNodeInfo field=new AccessibilityNodeInfo();field.editable=true;field.hint="Zoeken";
   if(i==1)field.text="eigen waarde";if(i==2)field.password=true;
   if(i==3)field.hint="Bericht";if(i==4)field.pkg="other";if(i==5)field.editable=false;
   b.change=()->{b.shown=false;f.root.children.add(field);};
   f.task.start(Goal.local("zoek naar origami"),null);time(11000);
   expect(b.clicks==1&&field.writes==(i==0?1:0)&&!f.task.active());
   if(i==0)expect(field.text.equals("origami"));
  }
  c=new Controls();c.task.start(Goal.local("zoek naar origami"),new Phone.Entry("Wallet","Wallet","example.wallet","A"));
  time(3000);expect(c.intents==0&&c.launches==0&&!c.task.active());
 }
 public static void main(String[] args){
  regular();cancelled();paused();scroll();search();
  System.out.println(n+" task runner checks OK • real runner, simulated screens, STOP, voice revision, app change, empty search only");
 }
}
