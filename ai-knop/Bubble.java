package nl.lokaal.aiknop;
import android.app.*;
import android.content.*;
import android.graphics.*;
import android.graphics.drawable.*;
import android.os.*;
import android.view.*;
import android.widget.*;
public class Bubble extends Service {
 static Bubble current;
 static boolean clearPath(int x,int y,int u,int v){
  Bubble b=current;
  if(b==null || !active || b.dot==null || !b.dot.isShown())return true;
  int[] a=new int[2];b.dot.getLocationOnScreen(a);
  float cx=a[0]+b.dot.getWidth()/2f,cy=a[1]+b.dot.getHeight()/2f;
  double dx=u-x,dy=v-y,len=dx*dx+dy*dy;
  double t=len==0?0:Math.min(1,Math.max(0,((cx-x)*dx+(cy-y)*dy)/len));
  return Math.hypot(cx-(x+t*dx),cy-(y+t*dy))>b.dot.getWidth()*.73;
 }
 static boolean active;
 static String failure;
 static Runnable listener;
 static void signal(){if(listener!=null)listener.run();}
 static void failed(RuntimeException e){failure=e.getClass().getSimpleName();active=false;signal();}
 void position(boolean reset){
  Rect r=wm.getCurrentWindowMetrics().getBounds();
  p.x=Placement.limit(reset?r.width()-p.width-16:p.x,r.width(),p.width);
  p.y=Placement.limit(reset?(r.height()-p.height)/2:p.y,r.height(),p.height);
  if(dot.isAttachedToWindow())wm.updateViewLayout(dot,p);
 }
 public void onConfigurationChanged(android.content.res.Configuration c){
  super.onConfigurationChanged(c);
  if(active)position(false);
 }
 WindowManager wm; TextView dot; WindowManager.LayoutParams p;
 Rect bounds; int x,y; float sx,sy; boolean moved;
 public IBinder onBind(Intent i){return null;}
 public void onCreate(){
  super.onCreate();
  getSystemService(NotificationManager.class).createNotificationChannel(new NotificationChannel("knop","AI-knop",2));
  PendingIntent open=PendingIntent.getActivity(this,0,new Intent(this,Main.class),PendingIntent.FLAG_IMMUTABLE);
  startForeground(1,new Notification.Builder(this,"knop").setSmallIcon(getApplicationInfo().icon).setContentTitle("AI-knop actief").setContentText("Houd de knop ingedrukt om te stoppen").setContentIntent(open).build());
  wm=getSystemService(WindowManager.class);
  int size=Math.round(54*getResources().getDisplayMetrics().density);
  p=new WindowManager.LayoutParams(size,size,WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY,WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE,PixelFormat.TRANSLUCENT);
  p.gravity=Gravity.TOP|Gravity.LEFT; p.x=getSharedPreferences("pos",0).getInt("x",wm.getCurrentWindowMetrics().getBounds().width()-size-16); p.y=getSharedPreferences("pos",0).getInt("y",size*4);
  dot=new Neon.Key(this);
  ((Neon.Key)dot).face(Neon.WAVE,"AI-knop activeren",Neon.BLACK,Neon.ICE,Neon.BLUE);
  dot.setBackground(Neon.frame(this));
  dot.setOnClickListener(v->{
   if(Controls.halt())return;
   try {startActivity(Speak.selected(this));}
   catch(RuntimeException e){Toast.makeText(this,"Openen mislukt",1).show();}
  });
  dot.setOnLongClickListener(v->{Controls.halt();stopSelf();return true;});
  dot.setOnTouchListener((v,e)->{
   int dx=(int)(e.getRawX()-sx),dy=(int)(e.getRawY()-sy);
   switch(e.getActionMasked()){
    case 0: bounds=wm.getCurrentWindowMetrics().getBounds(); sx=e.getRawX();sy=e.getRawY();x=p.x;y=p.y;moved=false;break;
    case 2:
     if(!moved && Math.hypot(dx,dy)>ViewConfiguration.get(this).getScaledTouchSlop()){moved=true;v.cancelLongPress();v.setPressed(false);}
     if(moved){Rect r=bounds;p.x=Math.max(0,Math.min(x+dx,r.width()-size));p.y=Math.max(0,Math.min(y+dy,r.height()-size));wm.updateViewLayout(v,p);}
     break;
    case 1: if(moved)getSharedPreferences("pos",0).edit().putInt("x",p.x).putInt("y",p.y).apply();
   }
   return moved;
  });
  try{
   position(false);
   wm.addView(dot,p);
   failure=null;
   active=true;current=this;
   signal();
  }catch(RuntimeException e){failed(e);stopSelf();}
 }
 public int onStartCommand(Intent i,int flags,int id){
  if(active && i!=null && i.getBooleanExtra("reset",false)){
   position(true);
   getSharedPreferences("pos",0).edit().putInt("x",p.x).putInt("y",p.y).apply();
  }
  return START_NOT_STICKY;}
 public void onDestroy(){current=null;active=false;signal();if(dot!=null && dot.isAttachedToWindow())wm.removeView(dot);super.onDestroy();}
}
