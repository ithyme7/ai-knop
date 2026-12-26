package nl.lokaal.aiknop;
import java.util.*;
import android.widget.*;
class Speak {static void launch(Controls c,String key){throw new AssertionError();}}
class Companion {
    Map<String,Runnable> ui=new HashMap<>();
    String shown;Controls c;
    Companion(Controls x){c=x;}
    LinearLayout pane(){return new LinearLayout(c);}
    LinearLayout row(LinearLayout a){return pane();}
    TextView text(LinearLayout a,String msg,int size,int color){shown+=msg+"\n";return new TextView();}
    TextView button(LinearLayout a,String title,boolean on,Runnable action){ui.put(title,action);return new TextView();}
    void copyButton(LinearLayout area,String value){ui.put("Kopieer",()->{});}
    void liveEdit(String draft,Live.Prior earlier){}
    void setHeader(String title,Runnable run,String alt,Runnable other){ui.put(title,run);ui.put(alt,other);}
    LinearLayout card(String title,String first,Runnable main,String second,Runnable alt){
        c.layout(Controls.CARD);shown="";setHeader(first,main,second,alt);return pane();
    }
    void tap(String key){assert ui.get(key)!=null:key;ui.get(key).run();}
}
