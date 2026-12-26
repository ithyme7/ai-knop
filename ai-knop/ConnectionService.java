package nl.lokaal.aiknop;

import android.app.*;
import android.content.*;
import android.os.IBinder;

/** Only during an existing user-started link. No new link or automatic restart. */
public final class ConnectionService extends Service {
    private static final String END="nl.lokaal.aiknop.DISCONNECT";
    private static ConnectionService running;
    static void keep(Context context){
        try{context.startForegroundService(new Intent(context,ConnectionService.class));}
        catch(RuntimeException unavailable){/* The current foreground task can still run. */}
    }
    static void release(){
        if(running!=null)running.stopSelf();
    }
    public IBinder onBind(Intent intent){return null;}
    @Override public int onStartCommand(Intent intent,int flags,int id){
        if(intent!=null&&END.equals(intent.getAction())){
            Controls.halt();ModelLink.disconnect();stopSelf();return START_NOT_STICKY;
        }
        try{
            NotificationManager m=getSystemService(NotificationManager.class);
            m.createNotificationChannel(new NotificationChannel("connection","Codex-verbinding",NotificationManager.IMPORTANCE_LOW));
            PendingIntent open=PendingIntent.getActivity(this,10,new Intent(this,Main.class)
                .setAction(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER),PendingIntent.FLAG_IMMUTABLE);
            PendingIntent end=PendingIntent.getService(this,11,new Intent(this,ConnectionService.class)
                .setAction(END),PendingIntent.FLAG_IMMUTABLE);
            Notification n=new Notification.Builder(this,"connection").setSmallIcon(getApplicationInfo().icon)
                .setContentTitle("AI-knop · Codex verbonden").setContentText("Tik om je opdracht te typen")
                .setOnlyAlertOnce(true).setOngoing(true).setContentIntent(open)
                .addAction(new Notification.Action.Builder((android.graphics.drawable.Icon)null,"Ontkoppelen",end).build()).build();
            startForeground(2,n);
            running=this;
            if(!ModelLink.ready())stopSelf();
        }catch(RuntimeException unavailable){stopSelf();}
        return START_NOT_STICKY;
    }
    @Override public void onDestroy(){
        if(running==this)running=null;
        super.onDestroy();
    }
}
