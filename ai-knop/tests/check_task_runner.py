"""Run the actual Android TaskRunner against deterministic, isolated screens.
No Android gestures, real app content, personal messages or network requests."""
import subprocess as sp,tempfile
from pathlib import Path
src=Path(__file__).resolve().parents[1]
stubs={
'android.os.Looper':'public class Looper {public static Looper getMainLooper(){return new Looper();}}',
'android.os.SystemClock':'''public class SystemClock{
 public static long elapsedRealtime(){return Handler.t;}
 public static long uptimeMillis(){return Handler.t;}
}''',
'android.os.Handler':'''import java.util.*;
public class Handler{
 static final TreeMap<Long,List<Runnable>> work=new TreeMap<>();
 public static long t;
 public Handler(Looper l){}
 public void postDelayed(Runnable job,long delay){work.computeIfAbsent(t+delay,key->new ArrayList<>()).add(job);}
 public void removeCallbacksAndMessages(Object unused){work.clear();}
 public static void waitFor(long ms){
  long end=t+ms;
  while(!work.isEmpty()&&work.firstKey()<=end){
    t=work.firstKey();for(Runnable job:work.pollFirstEntry().getValue())job.run();
  }
  t=end;
 }
}''',
'android.os.Bundle':'''public class Bundle{ public CharSequence text;
 public void putCharSequence(String k,CharSequence value){text=value;} }''',
'android.text.InputType':'public class InputType{public static final int TYPE_TEXT_FLAG_MULTI_LINE=131072;}',
'android.app.SearchManager':'public class SearchManager{public static final String QUERY="query";}',
'android.net.Uri':'public class Uri{public static String encode(String v){return v;} public static Uri parse(String v){return new Uri();}}',
'android.graphics.Rect':'''public class Rect{
 public int left,top;
 public Rect(){}public Rect(Rect r){left=r.left;top=r.top;}
 public boolean isEmpty(){return false;}public int centerX(){return left+20;}public int centerY(){return top+20;}
 public boolean contains(int x,int y){return x>=0&&y>=0&&x<1024&&y<1800;}
 public boolean equals(Object obj){return obj instanceof Rect&&((Rect)obj).left==left&&((Rect)obj).top==top;}
 public int hashCode(){return top*3000+left;}
}''',
'android.content.Intent':'''public class Intent{
 public String pkg,query,action;
 public static final String ACTION_SEARCH="SEARCH",ACTION_VIEW="VIEW";public static final int FLAG_ACTIVITY_NEW_TASK=1,FLAG_ACTIVITY_NO_ANIMATION=65536; public int flags;
 public Intent(String a){action=a;}public Intent(String a,android.net.Uri u){action=a;}
 public Intent setPackage(String p){pkg=p;return this;}
 public Intent putExtra(String k,String q){query=q;return this;}
 public Intent addFlags(int f){flags|=f;return this;}
}''',
'android.content.pm.ResolveInfo':'''public class ResolveInfo{
 public static class Activity {public boolean exported=true;public String packageName;}
 public final Activity activityInfo=new Activity();
}''',
'android.content.pm.PackageManager':'''public class PackageManager{
 public static final int MATCH_DEFAULT_ONLY=1;public boolean search;
 public ResolveInfo resolveActivity(android.content.Intent i,int flags){
  if(!search)return null;ResolveInfo r=new ResolveInfo();r.activityInfo.packageName=i.pkg;return r;
 }
}''',
'android.view.accessibility.AccessibilityEvent':'''public class AccessibilityEvent{
 public static final int TYPE_WINDOW_STATE_CHANGED=1;
 public int getEventType(){return 1;}public CharSequence getPackageName(){return "different.app";}
}''',
'android.view.accessibility.AccessibilityNodeInfo':'''import java.util.*;
import android.graphics.Rect;
public class AccessibilityNodeInfo{
 public static final int ACTION_CLICK=1,ACTION_SCROLL_FORWARD=2,ACTION_SET_TEXT=3;
 public static final String ACTION_ARGUMENT_SET_TEXT_CHARSEQUENCE="value";
 public static class AccessibilityAction{
  public static final AccessibilityAction ACTION_SET_TEXT=new AccessibilityAction(),ACTION_SCROLL_FORWARD=new AccessibilityAction();
 }
 public boolean shown=true,password,editable,clickable,check,scrollable;
 public int id=2,clicks,writes,swipes;
 public String text="",hint="",pkg="test.reader";
 public Runnable change;
 public Rect rect=new Rect();
 public List<AccessibilityNodeInfo> children=new ArrayList<>();
 public AccessibilityNodeInfo(){}
 public AccessibilityNodeInfo(String t,int y){text=t;rect.top=y;clickable=true;}
 public boolean isPassword(){return password;}public boolean isEditable(){return editable;}
 public boolean isCheckable(){return check;}public boolean isEnabled(){return true;}
 public boolean isScrollable(){return scrollable;}public boolean isClickable(){return clickable;}
 public boolean isVisibleToUser(){return shown;}
 public boolean isShowingHintText(){return false;}
 public CharSequence getText(){return text;}public CharSequence getContentDescription(){return "";}
 public CharSequence getHintText(){return hint;}public CharSequence getPackageName(){return pkg;}
 public int getInputType(){return 0;}public int getWindowId(){return id;}
 public void getBoundsInScreen(Rect b){b.top=rect.top;b.left=rect.left;}
 public int getChildCount(){return children.size();}
 public AccessibilityNodeInfo getChild(int i){return children.get(i);}
 public AccessibilityNodeInfo getParent(){return null;}
 public boolean refresh(){return shown;}
 public List<AccessibilityAction> getActionList(){return Arrays.asList(AccessibilityAction.ACTION_SET_TEXT,AccessibilityAction.ACTION_SCROLL_FORWARD);}
 public List<AccessibilityNodeInfo> findAccessibilityNodeInfosByText(String t){
  List<AccessibilityNodeInfo> list=new ArrayList<>();
  if(shown&&text.equalsIgnoreCase(t))list.add(this);
  for(AccessibilityNodeInfo item:children)list.addAll(item.findAccessibilityNodeInfosByText(t));
  return list;
 }
 public boolean performAction(int a,android.os.Bundle b){if(a!=ACTION_SET_TEXT)return false;text=b.text.toString();writes++;return true;}
 public boolean performAction(int a){
  if(a==ACTION_CLICK)clicks++;else if(a==ACTION_SCROLL_FORWARD)swipes++;else return false;
  if(change!=null)change.run();return true;
 }
}''',
'nl.lokaal.aiknop.TaskCursor':'''class TaskCursor{
 static int aims;TaskCursor(Controls c){}boolean attach(){return true;}
 void aim(android.graphics.Rect r){aims++;}
 void close(){}void pause(boolean p){}void hide(){}
}''',
'nl.lokaal.aiknop.Practice':'class Practice{static boolean ready;}',
'nl.lokaal.aiknop.PhoneApps':'''class PhoneApps{
 static boolean start(Controls c,Phone.Entry item){c.launches++;c.root.pkg=item.pkg;return true;}
}''',
'nl.lokaal.aiknop.Controls':'''import android.view.accessibility.AccessibilityNodeInfo;
class Controls{
 static final int TASK=9,PAUSED=10;
 int mode=7,targetId=2,launches,intents;
 boolean closing,visible=true;
 String targetPackage="test.reader",reason="";
 final android.graphics.Rect field=new android.graphics.Rect();
 final android.content.pm.PackageManager pm=new android.content.pm.PackageManager();
 final TaskRunner task=new TaskRunner(this);
 final AccessibilityNodeInfo root=new AccessibilityNodeInfo();
 final Label first=new Label(),second=new Label();
 static class Label{String text="";void setText(String s){text=s;}}
 final Helper helper=new Helper();
 static class Helper{void editGoal(){}}
 String draft;boolean typed;
 void layout(int m){mode=m;}
 String getPackageName(){return "nl.lokaal.aiknop";}
 void cancel(String r){task.stop();reason=r;mode=0;}
 void hint(String r){reason=r;}
 static boolean allowed(String p){return !Goal.sensitive(p);}
 boolean stopReady(){return visible&&!closing;}
 AccessibilityNodeInfo window(boolean pin){return window(pin,null,false);}
 AccessibilityNodeInfo window(boolean pin,String pkg,boolean allowKeyboard){
  if(!stopReady()||root.password||(pkg!=null&&!pkg.equals(root.pkg)))return null;
  if(pin){targetPackage=root.pkg;targetId=root.id;}
  return targetId==root.id&&targetPackage.equals(root.pkg)?root:null;
 }
 boolean matches(CharSequence actual,String value){return actual!=null&&value.equalsIgnoreCase(actual.toString());}
 android.content.pm.PackageManager getPackageManager(){return pm;}
 void startActivity(android.content.Intent i){
  if(i.flags!=(android.content.Intent.FLAG_ACTIVITY_NEW_TASK|android.content.Intent.FLAG_ACTIVITY_NO_ANIMATION))
   throw new AssertionError("Unexpected search launch flags");
  intents++;root.pkg=i.pkg;root.text=i.query;
 }
}'''}
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as h:
        paths=[]
        for name,source in stubs.items():
            path=Path(h)/(name.split('.')[-1]+'.java')
            path.write_text('package '+name.rsplit('.',1)[0]+';\n'+source+'\n');paths.append(str(path))
        sp.run(['javac','-cp',str(src/'classes'),'-sourcepath',h,'-d',h,*paths,str(src/'TaskRunner.java'),str(src/'tests/TestTaskRunner.java')],check=True)
        sp.run(['java','-cp',h+':'+str(src/'classes'),'nl.lokaal.aiknop.TestTaskRunner'],check=True,timeout=12)
