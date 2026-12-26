package nl.lokaal.aiknop;
import android.app.Activity;
import android.content.*;
import android.net.Uri;
import android.os.*;
import android.provider.MediaStore;
import android.widget.Toast;

public class Pick extends Activity {
 static Pick active;
 private long ticket;
 private Thread worker;
 static void dismiss(long id){
  Pick owner=active;
  if(owner!=null && owner.ticket==id && id!=0){
   active=null;
   if(owner.worker!=null)owner.worker.interrupt();
   try{owner.finishActivity(1);}catch(RuntimeException ignored){}
   owner.finish();
  }
 }
 private void deliver(Frames frames,String error){
  if(active!=this || ticket==0){if(frames!=null)frames.clear();return;}
  long id=ticket;ticket=0;active=null;finish();
  if(Controls.instance!=null)Controls.instance.helper.chosen(id,frames,error);
  else if(frames!=null)frames.clear();
 }
 @Override protected void onDestroy(){
  if(active==this)active=null;
  if(worker!=null)worker.interrupt();
  super.onDestroy();
 }
 public void onCreate(Bundle b){
  super.onCreate(b);
  ticket=getIntent().getLongExtra("attachment",0);
  if(ticket!=0){
   if(Controls.instance==null || !Controls.instance.helper.choosing(ticket)){finish();return;}
   active=this;
  }
  if(b!=null){if(b.getBoolean("preparing"))deliver(null,"Kies het bestand opnieuw.");return;}
  if(Build.VERSION.SDK_INT>=33){
   try {startActivityForResult(new Intent(MediaStore.ACTION_PICK_IMAGES),1); return;}
   catch(ActivityNotFoundException ignored){}
  }
  try {
   startActivityForResult(new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
     .setType("*/*").putExtra(Intent.EXTRA_MIME_TYPES,new String[]{"image/*","video/*"}),1);
  } catch(ActivityNotFoundException e){fail("Geen bestandskiezer gevonden");}
 }
 @Override protected void onSaveInstanceState(Bundle state){
  super.onSaveInstanceState(state);state.putBoolean("preparing",worker!=null);
 }
 void fail(String msg){if(ticket!=0){deliver(null,msg);return;}Toast.makeText(this,msg,Toast.LENGTH_LONG).show();finish();}
 protected void onActivityResult(int request,int result,Intent data){
  super.onActivityResult(request,result,data);
  if(request!=1 || result!=RESULT_OK || data==null){if(ticket!=0)deliver(null,null);else finish();return;}
  Uri file=data.getData();
  if(file==null || !"content".equals(file.getScheme())){fail("Kies één afbeelding of video");return;}
  try {
   String type=getContentResolver().getType(file);
   if(type==null || !(type.startsWith("image/") || type.startsWith("video/"))){fail("Onbekend bestandstype");return;}
   if(ticket!=0){
    worker=new Thread(()->{
     try{
      Frames value=Frames.prepare(getContentResolver(),file,type);
      runOnUiThread(()->deliver(value,null));
     }catch(Exception|OutOfMemoryError error){
      runOnUiThread(()->deliver(null,"Kies een foto of korte video van maximaal twee minuten."));
     }
    },"AI-voorbeeld");
    worker.start();return;
   }
   Intent send=new Intent(Intent.ACTION_SEND).setPackage("com.termux").setType(type);
   send.setClipData(ClipData.newRawUri("Schermhulp",file));
   send.putExtra(Intent.EXTRA_STREAM,file).addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
   startActivity(send);
   finish();
  } catch(RuntimeException e){fail("Delen mislukt. Kies in Galerij Delen → Termux.");}
 }
}
