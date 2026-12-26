def setup(stubs,add,rep,c,p):
    stubs['android.graphics.Path']='public class Path{public int x;public void moveTo(float x,float y){this.x=(int)x;}}'
    stubs['android.view.Display']='public class Display{public static final int DEFAULT_DISPLAY=0;}'
    rep('android.graphics.Rect','width(){return 1024;','width(){return left<0?1080:44;')
    rep('android.graphics.Rect','height(){return 1800;','height(){return 76;')
    add('android.graphics.Rect','public boolean contains(Rect r){return true;}')
    add('android.accessibilityservice.AccessibilityService','''public static class GestureResultCallback{
     public void onCompleted(GestureDescription d){}public void onCancelled(GestureDescription d){}
    }''')
    stubs['android.accessibilityservice.GestureDescription']='''public class GestureDescription {
     public int x;public static class Builder{
      GestureDescription d=new GestureDescription();
      public Builder addStroke(StrokeDescription s){d.x=s.x;return this;}
      public GestureDescription build(){return d;}
     }
     public static class StrokeDescription{
      int x;public StrokeDescription(android.graphics.Path p,long t,long ms){x=p.x;if(ms!=40)throw new AssertionError();}
     }
    }'''
    stubs['android.view.accessibility.AccessibilityWindowInfo']='''public class AccessibilityWindowInfo{
      public static final int TYPE_INPUT_METHOD=2;
      public int id=3;public AccessibilityNodeInfo root=new AccessibilityNodeInfo();
      public int getType(){return 2;}public int getId(){return id;}public int getDisplayId(){return 0;}
      public AccessibilityNodeInfo getRoot(){return root;}public void getBoundsInScreen(android.graphics.Rect b){b.left=-1;}
    }'''
    stubs[p+'Bubble']='class Bubble{static boolean clearPath(int x,int y,int u,int v){return true;}}'
    add(p+'TaskCursor','void gesture(int x,int y,int u,int v,int ms){aims++;}')
    add(c,'''static final int CARD=7,PLAY=4;
     KeyPointer keys=new KeyPointer(this);TaskCursor pointer;int taps;boolean inject=true;
     android.view.accessibility.AccessibilityWindowInfo w=new android.view.accessibility.AccessibilityWindowInfo();
     java.util.List<android.view.accessibility.AccessibilityWindowInfo> getWindows(){return java.util.Arrays.asList(w);}
     boolean clearOfStop(int x,int y,int u,int v){return !stopOverlap;}
     android.accessibilityservice.AccessibilityService.GestureResultCallback late;
     boolean dispatchGesture(android.accessibilityservice.GestureDescription g,
        android.accessibilityservice.AccessibilityService.GestureResultCallback cb,android.os.Handler h){
        taps++;late=cb;h.postDelayed(()->{
          if(inject){
            AccessibilityNodeInfo n=root.children.get(0);
            n.text+=(char)('a'+(g.x-20)/52);n.start=n.end=n.text.length();
          }
          cb.onCompleted(g);
        },40);return true;
     }''')
    rep(c,'live.stop();reason','keys.stop();live.stop();reason')
