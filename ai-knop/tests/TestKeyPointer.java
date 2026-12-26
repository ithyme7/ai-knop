package nl.lokaal.aiknop;
import android.os.Handler;
import android.view.accessibility.AccessibilityNodeInfo;
class TestKeyPointer {
 static void ok(boolean b){if(!b)throw new AssertionError("clock "+Handler.t);}
 public static void main(String[] args){
  ok(TextCommand.parse("typ met muis: appel").kind==TextCommand.POINTER);
  ok(TextCommand.parse("typ met de aanwijzer boom").value.equals("boom"));
  ok(!KeyPointer.valid("abc\n")&&!KeyPointer.valid("wachtwoord")&&!KeyPointer.valid("12345"));
  for(int mode=0;mode<10;mode++){
   Controls c=new Controls();Handler.t=0;
   AccessibilityNodeInfo field=new AccessibilityNodeInfo();
   field.type=1;field.focused=field.editable=true;c.root.children.add(field);
   AccessibilityNodeInfo board=c.w.root;board.id=3;board.pkg="com.samsung.android.honeyboard";
   for(int i=0;i<20;i++){
    AccessibilityNodeInfo key=new AccessibilityNodeInfo(""+(char)('A'+i),1100);
    key.rect.left=52*i;key.id=3;key.pkg=board.pkg;board.children.add(key);
   }
   if(mode==1)c.stopOverlap=true;
   if(mode==2)board.pkg="fake.ime";
   if(mode==3)board.children.get(18).text="A";
   if(mode==4)board.children.get(0).password=true;
   if(mode==5)c.inject=false;
   c.keys.start(EditorTarget.get(c,false),"appel");
   Handler.waitFor(150);
   if(mode==6){c.cancel("STOP");c.late.onCompleted(null);}
   if(mode==7)field.focused=false;
   if(mode==8)c.w.id=4;
   if(mode==9)c.root.pkg="another.app";
   Handler.waitFor(1200);
   if(mode==0)ok("appel".equals(field.text)&&c.taps==5);
   else if(mode<5)ok(c.taps==0);
   else ok(c.taps==1);
   ok(field.writes==0);
   ok(c.mode==0);
  }
  System.out.println("OK key pointer • 5 individual taps, key validation, protected content, STOP, focus and app changes (simulated IME)");
 }
}
