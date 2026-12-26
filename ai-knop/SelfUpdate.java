package nl.lokaal.aiknop;

import android.app.PendingIntent;
import android.content.*;
import android.content.pm.*;
import android.net.Uri;
import android.os.*;
import android.provider.Settings;
import android.system.Os;
import android.widget.Toast;
import java.io.*;
import java.nio.ByteBuffer;
import java.util.function.BooleanSupplier;
import static nl.lokaal.aiknop.UpdatePolicy.*;

/** Only a locally published release from the paired private descriptor.
 * Never interprets a model field, URI from a broadcast or a Downloads file. */
public final class SelfUpdate extends BroadcastReceiver {
    private static final Handler ui=new Handler(Looper.getMainLooper());
    private static final int FLAGS=PackageManager.GET_SIGNING_CERTIFICATES|PackageManager.GET_PERMISSIONS;
    private static boolean checking;
    private static Intent pending;
    private static SharedPreferences prefs(Context c){return c.getSharedPreferences("updates",0);}
    static boolean enabled(Context c){return prefs(c).getBoolean("enabled",true);}
    static boolean permitted(Context c){
        try{return c.getPackageManager().canRequestPackageInstalls();}
        catch(RuntimeException e){return false;}
    }
    static void enable(Context c,boolean on){
        prefs(c).edit().putBoolean("enabled",on).apply();
        if(!on)pending=null;
    }
    private static void notice(Context c,String msg){Toast.makeText(c,msg,Toast.LENGTH_LONG).show();}
    static boolean setup(Main m){
        if(!Main.foreground()||m!=Main.active||Controls.busy()||!enabled(m)||permitted(m))return false;
        try{
            m.startActivity(new Intent(Settings.ACTION_MANAGE_UNKNOWN_APP_SOURCES,
                Uri.fromParts("package",m.getPackageName(),null)).setPackage("com.android.settings"));
            return true;
        }catch(RuntimeException e){notice(m,"Open bij AI-knop de instelling Onbekende apps installeren.");return false;}
    }
    static boolean resume(Main m){
        if(pending==null||m!=Main.active||!Main.foreground()||!enabled(m)||!permitted(m)||!idle())return false;
        Intent confirmation=pending;pending=null;
        try{m.startActivity(confirmation);return true;}
        catch(RuntimeException e){notice(m,"Android kon de update niet openen.");return false;}
    }
    private static boolean idle(){
        Main m=Main.active;
        return !Controls.busy()&&(m==null||m.sheet==null||!m.sheet.isShowing());
    }
    static void check(Context c,ParcelFileDescriptor fd,BooleanSupplier linked){
        if(checking||pending!=null||fd.getStatSize()<=OFFSET+HEADER||!idle()||!enabled(c)||!permitted(c))return;
        checking=true;
        new Thread(()->{
            int id=-1,version=0;
            try{
                byte[] head=new byte[HEADER];
                if(Os.pread(fd.getFileDescriptor(),head,0,HEADER,OFFSET)!=HEADER)return;
                ByteBuffer b=ByteBuffer.wrap(head);
                if(b.getInt()!=MAGIC)return;
                version=b.getInt();int n=b.getInt();
                if(version<=prefs(c).getInt("attempt",0)||n<=0||n>MAX||fd.getStatSize()!=OFFSET+HEADER+n)return;
                byte[] apk=new byte[n];
                if(Os.pread(fd.getFileDescriptor(),apk,0,n,OFFSET+HEADER)!=n)return;
                id=stage(c,apk,version);
            }catch(Exception ignored){
                // The slot can be truncated by a new task. Retry only when idle.
            }finally{
                final int session=id,code=version;
                ui.post(()->{
                    checking=false;
                    if(session<0)return;
                    if(!linked.getAsBoolean()||!idle()||!enabled(c)||!permitted(c)){abandon(c,session);return;}
                    commit(c,session,code);
                });
            }
        },"AI-update").start();
    }
    private static PackageInstaller installer(Context c){return c.getPackageManager().getPackageInstaller();}
    private static void abandon(Context c,int id){
        try{installer(c).abandonSession(id);}catch(RuntimeException ignored){}
    }
    private static int stage(Context c,byte[] data,int code)throws Exception{
        PackageManager pm=c.getPackageManager();
        PackageInfo old=pm.getPackageInfo(c.getPackageName(),FLAGS);
        File tmp=File.createTempFile("update-",".apk",c.getCacheDir());
        try{
            try(FileOutputStream out=new FileOutputStream(tmp)){out.write(data);}
            PackageInfo next=pm.getPackageArchiveInfo(tmp.getAbsolutePath(),FLAGS);
            if(next==null||next.signingInfo==null||old.signingInfo==null||
               !accepts(old.packageName,next.packageName,old.getLongVersionCode(),next.getLongVersionCode(),code,
                 old.signingInfo.getApkContentsSigners(),next.signingInfo.getApkContentsSigners(),
                 old.requestedPermissions,next.requestedPermissions))return -1;
        }finally{tmp.delete();}
        PackageInstaller.SessionParams p=new PackageInstaller.SessionParams(PackageInstaller.SessionParams.MODE_FULL_INSTALL);
        p.setAppPackageName(c.getPackageName());p.setSize(data.length);
        p.setRequireUserAction(PackageInstaller.SessionParams.USER_ACTION_NOT_REQUIRED);
        int id=installer(c).createSession(p);
        try(PackageInstaller.Session s=installer(c).openSession(id);
            OutputStream out=s.openWrite("base.apk",0,data.length)){
            out.write(data);s.fsync(out);
        }catch(Exception e){abandon(c,id);throw e;}
        return id;
    }
    private static String action(Context c,int id){return c.getPackageName()+".RESULT."+id;}
    private static void commit(Context c,int id,int code){
        try(PackageInstaller.Session s=installer(c).openSession(id)){
            Intent result=new Intent(c,SelfUpdate.class).setAction(action(c,id));
            PendingIntent callback=PendingIntent.getBroadcast(c,id,result,PendingIntent.FLAG_CANCEL_CURRENT|PendingIntent.FLAG_MUTABLE);
            prefs(c).edit().putInt("session",id).putInt("attempt",code).apply();
            s.commit(callback.getIntentSender());
        }catch(Exception e){
            abandon(c,id);notice(c,"Bijwerken mislukt. Je huidige versie blijft werken.");
        }
    }
    @Override public void onReceive(Context c,Intent result){
        int id=result.getIntExtra(PackageInstaller.EXTRA_SESSION_ID,-1);
        if(id<0||id!=prefs(c).getInt("session",-1)||!action(c,id).equals(result.getAction()))return;
        int status=result.getIntExtra(PackageInstaller.EXTRA_STATUS,PackageInstaller.STATUS_FAILURE);
        if(status==PackageInstaller.STATUS_PENDING_USER_ACTION){
            if(!enabled(c)||!permitted(c)){abandon(c,id);return;}
            pending=result.getParcelableExtra(Intent.EXTRA_INTENT);
            if(pending!=null&&Main.active!=null&&resume(Main.active))return;
            notice(c,"Android vraagt nog akkoord. Open AI-knop om bij te werken.");
            return;
        }
        pending=null;prefs(c).edit().remove("session").apply();
        if(status!=PackageInstaller.STATUS_SUCCESS&&status!=PackageInstaller.STATUS_FAILURE_ABORTED)
            notice(c,"Android heeft de update niet geïnstalleerd. Je huidige versie blijft werken.");
    }
}
