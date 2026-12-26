package nl.lokaal.aiknop;

import android.accessibilityservice.AccessibilityService;
import android.accessibilityservice.GestureDescription;
import android.graphics.Path;
import android.graphics.Rect;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.Display;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.accessibility.AccessibilityWindowInfo;
import java.util.ArrayDeque;
import java.util.HashMap;
import java.util.Map;

/** Explicit local typing only. Inspect visible letter keys on demand.
 * Never record keyboard events, use inferred coordinates or press Enter. */
final class KeyPointer {
    private final Controls c;
    private final Handler ui=new Handler(Looper.getMainLooper());
    private final Map<Character,AccessibilityNodeInfo> keys=new HashMap<>();
    private EditorTarget field;
    private String text="";
    private long epoch,limit;
    private int index,ime;
    private boolean running;
    KeyPointer(Controls controls){c=controls;}
    static boolean valid(String text){
        return TextCommand.safe(text)&&text.matches("[a-zA-Z ]{1,64}")&&!Live.restricted(text);
    }
    void stop(){
        running=false;epoch++;ui.removeCallbacksAndMessages(null);field=null;
        keys.clear();text="";index=0;ime=-1;
    }
    void start(EditorTarget target,String value){
        if(!valid(value)||!target.available(TextCommand.POINTER)){
            c.cancel("Zet de cursor aan het eind. Gebruik 1 tot 64 letters en spaties.");return;
        }
        if(!c.stopReady()||c.mode!=Controls.CARD||c.closing)return;
        stop();field=target;text=value;running=true;limit=SystemClock.elapsedRealtime()+20000;
        c.layout(Controls.PLAY);
        c.first.setText("Toetsen");c.second.setText("0 / "+text.length());
        c.pointer=new TaskCursor(c);
        if(!c.pointer.attach()){c.cancel("Aanwijzer niet beschikbaar.");return;}
        later(130,()->begin(0));
    }
    private void later(long delay,Runnable job){
        final long token=epoch;
        ui.postDelayed(()->{
            if(!running||token!=epoch)return;
            if(c.mode!=Controls.PLAY||!c.stopReady()||c.closing||SystemClock.elapsedRealtime()>=limit){
                c.cancel("Typen gestopt.");return;
            }
            try{job.run();}catch(RuntimeException e){c.cancel("Toetsenbord gewijzigd. Typen gestopt.");}
        },delay);
    }
    private AccessibilityWindowInfo keyboard(){
        AccessibilityWindowInfo active=null;
        for(AccessibilityWindowInfo w:c.getWindows()){
            if(w.getDisplayId()!=Display.DEFAULT_DISPLAY||w.getType()!=AccessibilityWindowInfo.TYPE_INPUT_METHOD)continue;
            if(active!=null)return null;
            active=w;
        }
        return active;
    }
    boolean keyboardEvent(int id){
        if(!running||id<0)return false;
        try{
            AccessibilityWindowInfo w=keyboard();
            return w!=null&&w.getId()==id&&(ime<0||id==ime);
        }catch(RuntimeException ignored){return false;}
    }
    private static char label(CharSequence t){
        if(t==null)return 0;
        if(t.length()==1){
            char k=Character.toLowerCase(t.charAt(0));
            return k>='a'&&k<='z'||k==' '?k:0;
        }
        return "spatie".equalsIgnoreCase(t.toString())||"space".equalsIgnoreCase(t.toString())?' ':0;
    }
    static char letter(AccessibilityNodeInfo n){
        if(!n.isVisibleToUser()||!n.isEnabled()||!n.isClickable()||n.isEditable()||
           n.isPassword()||n.isCheckable()||Build.VERSION.SDK_INT>=34&&n.isAccessibilityDataSensitive())return 0;
        CharSequence t=n.getText(),d=n.getContentDescription();
        char a=label(t),b=label(d);
        if(t!=null&&t.length()>0&&d!=null&&d.length()>0&&a!=b)return 0;
        return a!=0?a:b;
    }
    private boolean map(AccessibilityWindowInfo w){
        keys.clear();
        AccessibilityNodeInfo root=w.getRoot();
        if(root==null)return false;
        String pkg=String.valueOf(root.getPackageName());
        if(!pkg.equals("com.samsung.android.honeyboard")&&!pkg.equals("com.sec.android.inputmethod")&&
            !pkg.equals("com.google.android.inputmethod.latin"))return false;
        ArrayDeque<AccessibilityNodeInfo> queue=new ArrayDeque<>();queue.add(root);
        int examined=0;
        while(!queue.isEmpty()){
            AccessibilityNodeInfo n=queue.remove();
            if(++examined>220||n.getWindowId()!=w.getId()||!pkg.equals(String.valueOf(n.getPackageName())))return false;
            char ch=letter(n);
            if(ch!=0){
                if(keys.containsKey(ch))keys.put(ch,null);else keys.put(ch,n);
            }
            int count=n.getChildCount();
            if(count+examined+queue.size()>220)return false;
            for(int i=0;i<count;i++){
                AccessibilityNodeInfo child=n.getChild(i);if(child!=null)queue.add(child);
            }
        }
        int count=0;
        for(AccessibilityNodeInfo key:keys.values())if(key!=null)count++;
        if(count<18)return false;
        for(int i=index;i<text.length();i++)if(keys.get(Character.toLowerCase(text.charAt(i)))==null)return false;
        return true;
    }
    private void begin(int attempt){
        if(!field.follows(EditorTarget.get(c,false),"")){c.cancel("Het tekstvak is veranderd.");return;}
        AccessibilityWindowInfo w=keyboard();
        if(w!=null&&map(w)){ime=w.getId();press();return;}
        if(attempt==0&&w==null)field.showKeys();
        if(attempt<3){later(180,()->begin(attempt+1));return;}
        c.cancel("Geen herkenbare toetsen. Gebruik ‘typ:’ voor directe invoer.");
    }
    private void press(){
        if(!field.follows(EditorTarget.get(c,false),text.substring(0,index))){c.cancel("Tekstvak gewijzigd.");return;}
        AccessibilityWindowInfo w=keyboard();
        if(w==null||w.getId()!=ime){c.cancel("Toetsenbord gesloten.");return;}
        char ch=Character.toLowerCase(text.charAt(index));
        AccessibilityNodeInfo n=keys.get(ch);
        if(n==null||!n.refresh()||letter(n)!=ch){
            if(!map(w)){c.cancel("Toetsenbord veranderd.");return;}
            n=keys.get(ch);
        }
        Rect key=new Rect(),box=new Rect();w.getBoundsInScreen(box);
        n.getBoundsInScreen(key);
        int x=key.centerX(),y=key.centerY();
        if(n.getWindowId()!=ime||key.width()<c.dp(9)||key.height()<c.dp(12)||
            key.height()>c.dp(110)||(ch!=' '&&key.width()>box.width()/5)||!box.contains(key)||
            !c.clearOfStop(x,y,x,y)||!Bubble.clearPath(x,y,x,y)||!c.stopReady()){
            c.cancel("Toets niet vrij bereikbaar.");return;
        }
        c.pointer.gesture(x,y,x,y,40);
        Path path=new Path();path.moveTo(x,y);
        GestureDescription g=new GestureDescription.Builder()
            .addStroke(new GestureDescription.StrokeDescription(path,0,40)).build();
        final long token=epoch;final int pos=index;
        AccessibilityService.GestureResultCallback cb=new AccessibilityService.GestureResultCallback(){
            boolean returned;
            @Override public void onCompleted(GestureDescription g){
                if(!returned&&running&&token==epoch&&pos==index){returned=true;later(52,()->verify(0));}
            }
            @Override public void onCancelled(GestureDescription g){
                if(!returned&&running&&token==epoch&&pos==index){returned=true;c.cancel("Typen onderbroken.");}
            }
        };
        if(!c.dispatchGesture(g,cb,ui)){c.cancel("Android weigerde de tik.");return;}
        later(1200,()->{if(pos==index)c.cancel("Geen reactie op de toets.");});
    }
    private void verify(int retry){
        EditorTarget now=EditorTarget.get(c,false);
        if(!field.follows(now,text.substring(0,index+1))){
            if(retry<4&&field.follows(now,text.substring(0,index))){later(65,()->verify(retry+1));return;}
            c.cancel("De invoer wijkt af. Controleer het tekstvak.");return;
        }
        index++;c.second.setText(index+" / "+text.length());
        if(index==text.length()){c.cancel("Toetsen klaar");return;}
        press();
    }
}
