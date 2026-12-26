package nl.lokaal.aiknop;
import android.content.*;
import android.content.pm.ProviderInfo;
import android.net.Uri;
import android.os.*;
import android.provider.DocumentsContract;
import android.provider.MediaStore;
import android.system.*;
import android.widget.Toast;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Arrays;
import java.util.concurrent.atomic.AtomicBoolean;

/** Single-use handoff from the linked Termux app, plain text only. No
 * filesystem permission, destination parameter, overwrite or inbox scan. */
final class ReportExport {
    static final String ACTION="nl.lokaal.aiknop.RAPPORT";
    private static final String AUTH="com.termux.documents";
    private static final AtomicBoolean busy=new AtomicBoolean();
    private static volatile int epoch;
    static void stop(){epoch++;}
    static void save(Main owner,Intent i){
        Uri u=i.getData();
        int flags=Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_WRITE_URI_PERMISSION;
        if(!ACTION.equals(i.getAction())||u==null||!"content".equals(u.getScheme())||!AUTH.equals(u.getAuthority())
            ||(i.getFlags()&flags)!=flags||!ModelLink.live()||!busy.compareAndSet(false,true))return;
        int ticket=++epoch;
        Context c=owner.getApplicationContext();
        new Thread(()->{
            String saved="";
            try{
                ProviderInfo provider=c.getPackageManager().resolveContentProvider(AUTH,0);
                String path=DocumentsContract.getDocumentId(u);
                if(provider==null||!"com.termux".equals(provider.packageName)||
                    !path.matches("/data/data/com[.]termux/files/home/AI-werk/proeven/[a-f0-9]{64}[.]rapport")||
                    !DocumentsContract.buildDocumentUri(AUTH,path).equals(u))return;
                ContentResolver r=c.getContentResolver();
                try(ParcelFileDescriptor file=r.openFileDescriptor(u,"rw")){
                    if(file==null||file.getStatSize()<128||file.getStatSize()>98304||
                       !OsConstants.S_ISREG(Os.fstat(file.getFileDescriptor()).st_mode))return;
                    byte[] data=new byte[(int)file.getStatSize()];
                    if(Os.pread(file.getFileDescriptor(),data,0,data.length,0)!=data.length)return;
                    String plain=new String(data,StandardCharsets.UTF_8);
                    if(!plain.startsWith("AI-knop  |  Technisch rapport\n")||
                       !Arrays.equals(data,plain.getBytes(StandardCharsets.UTF_8))||
                       plain.matches("(?s).*[\\p{Cf}\\p{Cs}\\x00-\\x09\\x0B-\\x1F].*"))return;
                    StringBuilder sig=new StringBuilder();
                    for(byte b:MessageDigest.getInstance("SHA-256").digest(data))
                        sig.append(String.format(java.util.Locale.ROOT,"%02x",b&255));
                    if(!path.endsWith("/"+sig+".rapport")||epoch!=ticket)return;
                    ContentValues v=new ContentValues();
                    String name=plain.startsWith("AI-knop  |  Technisch rapport\nAI-knop 7.7 · ")?
                        "AI-knop-rapport-7.7.txt":"AI-knop-rapport-"+sig.substring(0,8)+".txt";
                    v.put(MediaStore.MediaColumns.DISPLAY_NAME,name);
                    v.put(MediaStore.MediaColumns.MIME_TYPE,"text/plain");
                    v.put(MediaStore.MediaColumns.RELATIVE_PATH,Environment.DIRECTORY_DOWNLOADS);
                    v.put(MediaStore.MediaColumns.IS_PENDING,1);
                    Uri out=r.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI,v);
                    if(out==null)return;
                    try(OutputStream os=r.openOutputStream(out)){os.write(data);}
                    try(InputStream in=r.openInputStream(out)){
                        int at=0,n;byte[] read=new byte[data.length];
                        while(at<data.length&&(n=in.read(read,at,read.length-at))>0)at+=n;
                        if(at!=data.length||in.read()!=-1||!Arrays.equals(read,data)||epoch!=ticket)return;
                    }
                    v.clear();v.put(MediaStore.MediaColumns.IS_PENDING,0);
                    if(r.update(out,v,null,null)!=1)return;
                    try(android.database.Cursor row=r.query(out,new String[]{MediaStore.MediaColumns.DISPLAY_NAME},null,null,null)){
                        if(row==null||!row.moveToFirst())return;
                        saved=row.getString(0);
                    }
                    byte[] ack=("\nDOWNLOAD "+saved+"\n").getBytes(StandardCharsets.UTF_8);
                    Os.pwrite(file.getFileDescriptor(),ack,0,ack.length,data.length);
                }
            }catch(Exception ignored){}
            finally{
                busy.set(false);
                String fileName=saved;
                owner.runOnUiThread(()->{
                    if(!fileName.isEmpty())Toast.makeText(c,"Downloads · "+fileName,Toast.LENGTH_SHORT).show();
                    if(!owner.isDestroyed()&&!owner.isFinishing())owner.finish();
                });
            }
        },"AI-knop-rapport").start();
    }
    private ReportExport(){}
}
