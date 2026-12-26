package nl.lokaal.aiknop;
import android.service.quicksettings.TileService;
import android.app.PendingIntent;
import android.os.Build;
public class Quick extends TileService {
 public void onClick(){
  super.onClick();
  if(Controls.halt())return;
  if(isLocked()){unlockAndRun(this::launch);return;}
  launch();
 }
 void launch(){
  if(Build.VERSION.SDK_INT>=34)
   startActivityAndCollapse(PendingIntent.getActivity(this,4,Speak.selected(this),PendingIntent.FLAG_IMMUTABLE|PendingIntent.FLAG_UPDATE_CURRENT));
  else startActivityAndCollapse(Speak.selected(this));
 }
}
