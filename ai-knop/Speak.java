package nl.lokaal.aiknop;
import android.app.*;
import android.content.*;
import android.os.Bundle;
import android.speech.RecognizerIntent;
import android.provider.Settings;
import android.widget.Toast;
import java.util.ArrayList;
public class Speak extends Activity {
 static Speak active;
 private long ticket;
 static void dismiss(long id){
  Speak owner=active;
  if(owner!=null && owner.ticket==id && id!=0){
   active=null;
   try{owner.finishActivity(1);}catch(RuntimeException ignored){}
   owner.finish();
  }
 }
 void deliver(String text){
  long id=ticket;ticket=0;
  if(active==this)active=null;
  finish();
  Controls service=Controls.instance;
  if(service!=null && id!=0)service.helper.recognized(id,text);
 }
 @Override protected void onDestroy(){
  if(active==this)active=null;
  super.onDestroy();
 }
 static Intent chat(){return new Intent(Intent.ACTION_ASSIST).setPackage("com.openai.chatgpt").addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);}
 static Intent selected(Context c){
  if(c.getSharedPreferences("pos",0).getBoolean("pick",false)) return new Intent(c,Pick.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
  return c.getSharedPreferences("pos",0).getBoolean("voice",false)
    ? new Intent(c,Speak.class).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK) : chat();
 }
 public void onCreate(Bundle b){
  super.onCreate(b);
  ticket=getIntent().getLongExtra("speech",0);
  if(ticket!=0){
   if(Controls.instance==null||!Controls.instance.helper.listening(ticket)){finish();return;}
   active=this;
  }
  if(b!=null)return;
  try{
   startActivityForResult(new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH)
    .putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL,RecognizerIntent.LANGUAGE_MODEL_FREE_FORM)
    .putExtra(RecognizerIntent.EXTRA_LANGUAGE,"nl-NL")
    .putExtra(RecognizerIntent.EXTRA_PREFER_OFFLINE,true)
    .putExtra(RecognizerIntent.EXTRA_PROMPT,"Zeg ‘open Insta’ of stel een vraag"),1);
  }catch(RuntimeException e){if(ticket!=0)deliver("");else fail("Geen spraakherkenning beschikbaar");}
 }
 void fail(String m){Toast.makeText(this,m,Toast.LENGTH_SHORT).show();finish();}
 protected void onActivityResult(int request,int result,Intent data){
  super.onActivityResult(request,result,data);
  if(ticket!=0){
   ArrayList<String> phrases=result==RESULT_OK&&data!=null?data.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS):null;
   deliver(phrases!=null&&!phrases.isEmpty()?phrases.get(0):null);return;
  }
  if(result!=RESULT_OK || data==null){finish();return;}
  ArrayList<String> words=data.getStringArrayListExtra(RecognizerIntent.EXTRA_RESULTS);
  if(words==null || words.isEmpty()){finish();return;}
  String name=Phone.requested(words.get(0));
  String command=Commands.parse(name.isEmpty()?words.get(0):name);
  if(!name.isEmpty()&&command.isEmpty()){PhoneApps.offer(this,name,true);return;}
  if(!launch(this,command))fail("Probeer ‘open Insta’ of tik op Tekst.");else finish();
 }
 static boolean launch(Context ctx, String command){
  Intent i;
  switch(command){
   case "pick": i=new Intent(ctx,Pick.class);break;
   case "chat": i=chat();break;
   case "camera": i=new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER).setPackage("com.sec.android.app.camera");break;
   case "settings": i=new Intent(Settings.ACTION_SETTINGS);break;
   case "wifi": i=new Intent(Settings.Panel.ACTION_INTERNET_CONNECTIVITY);break;
   case "bluetooth": i=new Intent(Settings.ACTION_BLUETOOTH_SETTINGS);break;
   case "volume": i=new Intent(Settings.Panel.ACTION_VOLUME);break;
   case "sound": i=new Intent(Settings.ACTION_SOUND_SETTINGS);break;
   case "display": i=new Intent(Settings.ACTION_DISPLAY_SETTINGS);break;
   case "appsettings": i=new Intent(Settings.ACTION_MANAGE_APPLICATIONS_SETTINGS);break;
   case "location": i=new Intent(Settings.ACTION_LOCATION_SOURCE_SETTINGS);break;
   case "notifications": i=new Intent("android.settings.NOTIFICATION_SETTINGS");break;
   case "airplane": i=new Intent(Settings.ACTION_AIRPLANE_MODE_SETTINGS);break;
   case "storage": i=new Intent(Settings.ACTION_INTERNAL_STORAGE_SETTINGS);break;
   case "battery": i=new Intent(Settings.ACTION_BATTERY_SAVER_SETTINGS);break;
   case "date": i=new Intent(Settings.ACTION_DATE_SETTINGS);break;
   case "calc": i=new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER).setPackage("com.sec.android.app.popupcalculator");break;
   case "calendar": i=new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER).setPackage("com.samsung.android.calendar");break;
   case "home": i=new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_HOME);break;
   case "termux": i=new Intent(Intent.ACTION_MAIN).addCategory(Intent.CATEGORY_LAUNCHER).setPackage("com.termux");break;
   case "stop": Controls.halt();ctx.stopService(new Intent(ctx,Bubble.class));return true;
   default:return false;
  }
  try{ctx.startActivity(i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));return true;}
  catch(RuntimeException e){return false;}
 }
}
