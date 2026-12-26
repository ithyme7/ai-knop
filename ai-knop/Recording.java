package nl.lokaal.aiknop;
import android.content.Context;
import android.os.*;
import android.view.*;
import android.widget.*;
import java.util.WeakHashMap;
import static android.view.WindowManager.LayoutParams.FLAG_SECURE;

/** UI thread only. No capture, file access or system settings. */
final class Recording {
    private static final Handler ui=new Handler(Looper.getMainLooper());
    private static boolean active;
    private static final RecordingPolicy policy=new RecordingPolicy();
    private static final WeakHashMap<TaskCursor,Boolean> cursors=new WeakHashMap<>();
    private static final WeakHashMap<TextSheet,Boolean> sheets=new WeakHashMap<>();
    private static final Runnable expire=Recording::off;
    static boolean visible(){return policy.allowed(SystemClock.elapsedRealtime());}
    static int secure(){return visible()?0:FLAG_SECURE;}
    static void attach(TaskCursor c){cursors.put(c,true);}
    static void attach(TextSheet s){sheets.put(s,true);s.recordingChanged();}
    static void detach(TaskCursor c){cursors.remove(c);}
    static void detach(TextSheet s){sheets.remove(s);}
    static boolean command(Context ctx,EditText field){
        int choice=RecordingPolicy.command(field.getText().toString());
        if(choice==0)return false;
        field.setText("");
        if(choice>0){
            ui.removeCallbacks(expire);
            active=true;policy.allow(SystemClock.elapsedRealtime());
            ui.postDelayed(expire,RecordingPolicy.DURATION);
            refresh();
            Toast.makeText(ctx,"AI-knop is 5 minuten zichtbaar in opnames, ook je tekst. Start de Samsung-schermrecorder zelf.",Toast.LENGTH_LONG).show();
        }else{
            off();Toast.makeText(ctx,"AI-knop is weer afgeschermd.",Toast.LENGTH_SHORT).show();
        }
        field.setHint(visible()?"● Film · typ je opdracht…":"Je opdracht…");
        return true;
    }
    static void off(){
        if(!active)return;
        active=false;
        ui.removeCallbacks(expire);policy.reset();refresh();
    }
    private static void refresh(){
        Controls c=Controls.instance;
        if(c!=null)c.recordingChanged();
        for(TextSheet s:sheets.keySet().toArray(new TextSheet[0]))s.recordingChanged();
        for(TaskCursor p:cursors.keySet().toArray(new TaskCursor[0]))p.recordingChanged();
    }
}
