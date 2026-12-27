package nl.lokaal.aiknop;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;

/** Actual extracted window() methods with completely synthetic Android types.
 * Tests state and guard equivalence, not binder calls or Android behavior. */
final class WindowFixtureTest {
    static int checks;
    static void check(boolean ok,String msg){checks++;if(!ok)throw new AssertionError(msg);}
    static final class Rect {
        int left,top,right,bottom;
        Rect(){}
        Rect(int l,int t,int r,int b){left=l;top=t;right=r;bottom=b;}
        void set(Rect r){left=r.left;top=r.top;right=r.right;bottom=r.bottom;}
        void inset(int x,int y){inset(x,y,x,y);}
        void inset(int l,int t,int r,int b){left+=l;top+=t;right-=r;bottom-=b;}
        int width(){return right-left;}
        int height(){return bottom-top;}
        boolean intersect(Rect r){
            if(right<=r.left||left>=r.right||bottom<=r.top||top>=r.bottom)return false;
            left=Math.max(left,r.left);top=Math.max(top,r.top);
            right=Math.min(right,r.right);bottom=Math.min(bottom,r.bottom);return true;
        }
        public boolean equals(Object other){if(!(other instanceof Rect))return false;
            Rect r=(Rect)other;return left==r.left&&top==r.top&&right==r.right&&bottom==r.bottom;}
        public int hashCode(){return Arrays.hashCode(new int[]{left,top,right,bottom});}
        public String toString(){return left+","+top+","+right+","+bottom;}
    }
    static final class Display {static final int DEFAULT_DISPLAY=0;}
    static final class AccessibilityNodeInfo {
        static final int FOCUS_INPUT=1;
        String pkg="fixture.reader";boolean password,missingPackage,hasFocus=true;
        CharSequence getPackageName(){return missingPackage?null:pkg;}
        AccessibilityNodeInfo findFocus(int focus){return hasFocus?this:null;}
        boolean isPassword(){return password;}
    }
    static final class AccessibilityWindowInfo {
        static final int TYPE_APPLICATION=1,TYPE_ACCESSIBILITY_OVERLAY=2,TYPE_INPUT_METHOD=3;
        int kind=TYPE_APPLICATION,id=41,display=0;
        boolean focused=true,active=true,pip,missingRoot;
        final AccessibilityNodeInfo root=new AccessibilityNodeInfo();
        Rect bounds=new Rect(0,0,1000,2000);
        int getType(){return kind;}
        int getId(){return id;}
        int getDisplayId(){return display;}
        boolean isFocused(){return focused;}
        boolean isActive(){return active;}
        boolean isInPictureInPictureMode(){return pip;}
        AccessibilityNodeInfo getRoot(){return missingRoot?null:root;}
        void getBoundsInScreen(Rect r){r.set(bounds);}
    }
    static final class Insets {int left=1,top=10,right=1,bottom=20;}
    static final class WindowInsets {
        static final class Type {
            static int systemBars(){return 1;}
            static int displayCutout(){return 2;}
        }
        Insets getInsetsIgnoringVisibility(int ignored){return new Insets();}
    }
    static final class WindowMetrics {
        Rect getBounds(){return new Rect(0,0,1000,2000);}
        WindowInsets getWindowInsets(){return new WindowInsets();}
    }
    static final class WindowManager {
        boolean fail;
        WindowMetrics getCurrentWindowMetrics(){if(fail)throw new IllegalStateException();return new WindowMetrics();}
    }
    static final class Goal {static boolean sensitive(String pkg){return pkg.equals("fixture.secret");}}
    static final class Dock {int ime=30;}
    static abstract class Shared {
        static final int LIVE=1,LIVE_PAUSE=2;
        String targetPackage="fixture.old";
        int targetId=9,mode=LIVE;
        boolean liveBottom,ready=true;
        final Rect field=new Rect(10,11,120,130),targetBounds=new Rect(0,0,200,300);
        final WindowManager wm=new WindowManager();
        final Dock dock=new Dock();
        final List<AccessibilityWindowInfo> windows=new ArrayList<>();
        Shared(){windows.add(new AccessibilityWindowInfo());}
        boolean stopReady(){return ready;}
        List<AccessibilityWindowInfo> getWindows(){return windows;}
        int dp(int x){return x;}
        static boolean allowed(String pkg){return !pkg.isEmpty()&&!pkg.equals("fixture.denied");}
        String state(){return targetPackage+"|"+targetId+"|"+targetBounds+"|"+field;}
        abstract AccessibilityNodeInfo window(boolean pin,String expected,boolean allowKeyboard);
    }
    static final class Frozen extends Shared {
        // FROZEN_METHODS
    }
    static final class Candidate extends Shared {
        // CANDIDATE_METHODS
    }

    static void configure(Shared c,int trial){
        AccessibilityWindowInfo w=c.windows.get(0);
        switch(trial){
            case 0:break;
            case 1:c.ready=false;break;
            case 2:w.kind=99;break;
            case 3:w.pip=true;break;
            case 4:w.display=2;break;
            case 5:w.missingRoot=true;break;
            case 6:w.root.missingPackage=true;break;
            case 7:w.root.pkg="fixture.other";break;
            case 8:w.root.pkg="fixture.denied";break;
            case 9:w.root.pkg="fixture.secret";break;
            case 10:w.root.password=true;break;
            case 11:w.focused=w.active=false;break;
            case 12:w.bounds=new Rect(40,40,130,130);break;
            case 13:w.bounds=new Rect(2000,3000,2100,3100);break;
            case 14:c.wm.fail=true;break;
            case 15:w.id=77;break;
            case 16:c.liveBottom=true;break;
            case 17:c.mode=Shared.LIVE_PAUSE;break;
            case 18:{AccessibilityWindowInfo o=new AccessibilityWindowInfo();o.kind=AccessibilityWindowInfo.TYPE_ACCESSIBILITY_OVERLAY;c.windows.add(0,o);break;}
            case 19:{AccessibilityWindowInfo o=new AccessibilityWindowInfo();o.kind=AccessibilityWindowInfo.TYPE_INPUT_METHOD;c.windows.add(0,o);break;}
            case 20:w.root.hasFocus=false;break;
            case 21:c.targetPackage=w.root.pkg;c.targetId=w.id;c.targetBounds.set(w.bounds);break;
            default:throw new AssertionError("unknown fixture");
        }
    }

    public static void main(String[] args){
        int baseline=0,early=0;
        for(int trial=0;trial<22;trial++){
            for(boolean pin:new boolean[]{false,true})for(boolean keyboard:new boolean[]{false,true}){
                Frozen b=new Frozen();Candidate c=new Candidate();configure(b,trial);configure(c,trial);
                String pkg=trial==9?"fixture.secret":"fixture.reader";
                boolean okB=b.window(pin,pkg,keyboard)!=null,okC=c.window(pin,pkg,keyboard)!=null;
                check(okB==okC&&b.state().equals(c.state()),"ordinary behavior changed "+trial);baseline++;
            }
            Frozen b=new Frozen();Candidate c=new Candidate();configure(b,trial);configure(c,trial);
            String pkg=trial==9?"fixture.secret":"fixture.reader";
            String before=c.state();
            boolean found=c.arrivalWindow(pkg,41,false)!=null;
            check(before.equals(c.state()),"read-only early probe changed binding "+trial);
            boolean bound=c.arrivalWindow(pkg,41,true)!=null;
            check(found==bound,"matching early probes diverged "+trial);
            boolean normal=b.window(true,pkg,true)!=null;
            boolean wrongWindow=trial==15;
            check(bound==(normal&&!wrongWindow),"early accepted mismatched guard "+trial);
            if(bound)check(c.state().equals(b.state()),"early bind state differs "+trial);
            else check(c.state().equals(before),"failed early bind modified state "+trial);
            early++;
        }
        Candidate c=new Candidate();
        String before=c.state();
        check(c.arrivalWindow(null,41,true)==null,"no package");
        check(c.arrivalWindow("fixture.reader",-1,true)==null,"no event window");
        check(before.equals(c.state()),"invalid event mutated state");
        System.out.println("{\"ordinary_equivalence_cases\":"+baseline+",\"early_guard_cases\":"+early+",\"assertions\":"+checks+"}");
    }
}
