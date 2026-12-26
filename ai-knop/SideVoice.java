package nl.lokaal.aiknop;

import android.app.Activity;
import android.app.KeyguardManager;
import android.content.Intent;
import android.os.Bundle;
import android.os.PowerManager;
import android.os.SystemClock;
import android.widget.Toast;

/** Samsung launches this as an app. No keyboard interception and no voice
 * data, commands or target information are accepted from the intent. */
public final class SideVoice extends Activity {
    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        try {
            Intent launch=getIntent();
            if(saved!=null||launch==null||!Intent.ACTION_MAIN.equals(launch.getAction())
                ||(launch.getFlags()&Intent.FLAG_ACTIVITY_LAUNCHED_FROM_HISTORY)!=0)return;
            if(!getSystemService(PowerManager.class).isInteractive()
                ||getSystemService(KeyguardManager.class).isKeyguardLocked())return;
            if(VoiceMain.stopActive())return;
            Controls c=Controls.instance;
            if(c==null||c.closing){
                VoiceMain.launch(this);
                return;
            }
            if(c.mode==Controls.WRITE&&!c.side.queued()){
                if(c.input!=null&&c.input.length()>0){
                    c.hint("Je tekst blijft staan. Verstuur met Ga of sluit met STOP.");
                    return;
                }
                if(c.stopReady())c.helper.listen();
                return;
            }
            if(Controls.busy()||c.side.queued()){
                c.stopNow();return;
            }
            if(!c.stopReady()||!c.gate.ready(SystemClock.uptimeMillis()))return;
            final long ticket=c.side.queue(c.gate);
            // Release the no-display activity before pinning the underlying app.
            c.actions.postDelayed(()->{
                if(c.side.take(ticket,c.gate)&&Controls.instance==c&&!c.closing
                    &&!Controls.busy()&&c.stopReady())c.helper.listen();
            },80);
        } finally { finish(); }
    }
}
