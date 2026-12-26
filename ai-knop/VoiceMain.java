package nl.lokaal.aiknop;
import android.app.*;
import android.content.Intent;
import android.os.*;
import android.speech.RecognizerIntent;
import android.widget.Toast;
import java.util.ArrayList;

/** Foreground one-shot speech when there is no accessibility service.
 * Only launched internally. Never accept text from launch intent extras. */
public final class VoiceMain extends Main {
    private static VoiceMain current;
    private static final int REQUEST=37;
    private boolean listening;
    static boolean stopActive(){
        VoiceMain owner=current;
        if(owner!=null&&owner.listening){
            owner.listening=false;
            try{owner.finishActivity(REQUEST);}catch(RuntimeException ignored){}
            owner.finish();return true;
        }
        Main m=Main.active;
        return m!=null&&m.sheet!=null&&m.sheet.stopForKey();
    }
    static void launch(Activity caller){
        try{caller.startActivity(new Intent(caller,VoiceMain.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));}
        catch(RuntimeException e){Toast.makeText(caller,"Open AI-knop om te typen.",Toast.LENGTH_SHORT).show();}
    }
    @Override public void onCreate(Bundle b){
        super.onCreate(b);
        if(b!=null||Controls.busy()){finish();return;}
        current=this;listening=true;
        try{
            startActivityForResult(new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
                .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
                .putExtra(RecognizerIntent.EXTRA_LANGUAGE,"nl-NL")
                .putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE,true)
                .putExtra(RecognizerIntent.EXTRA_PROMPT,"Wat wil je vragen?"),REQUEST);
        }catch(RuntimeException e){listening=false;direct();}
    }
    @Override protected void onActivityResult(int request,int result,Intent data){
        super.onActivityResult(request,result,data);
        if(!listening||request!=REQUEST||current!=this||isFinishing())return;
        listening=false;
        if(result!=RESULT_OK||data==null||getSystemService(KeyguardManager.class).isKeyguardLocked()||
           !getSystemService(PowerManager.class).isInteractive()){finish();return;}
        ArrayList<String> words=data.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS);
        if(words==null||words.isEmpty()||!Assistant.clean(words.get(0),400)){finish();return;}
        String phrase=words.get(0);
        direct();
        sheet.getWindow().getDecorView().post(()->{
            if(current==this&&sheet!=null&&sheet.isShowing()&&!isFinishing()
               &&!getSystemService(KeyguardManager.class).isKeyguardLocked())sheet.speech(phrase);
        });
    }
    @Override public void onDestroy(){
        if(current==this)current=null;
        listening=false;super.onDestroy();
    }
}
