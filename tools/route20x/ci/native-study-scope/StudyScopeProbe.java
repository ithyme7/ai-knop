package nl.lokaal.aiknop;

import android.content.SharedPreferences;
import android.graphics.Rect;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import java.io.File;
import java.io.FileOutputStream;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.util.UUID;
import org.json.JSONObject;

/** Owned CI AVD only. Actual study scope and native scan, no model peer,
 * composer, task execution, tap, screenshot, gesture or arbitrary goal. */
public final class StudyScopeProbe extends Controls {
    private static final String A="nl.routeproef.atlas",B="nl.routeproef.kompas";
    private final Handler probe=new Handler(Looper.getMainLooper());
    private final StudyScope proof=new StudyScope(this);
    private final String process=UUID.randomUUID().toString();
    private LiveScreen savedA;
    private RouteKernel.Scope keyA,keyB;
    private boolean busy;
    private final Runnable tick=new Runnable(){
        public void run(){
            if(closing)return;
            try{if(!busy)readRequest();}
            catch(Exception e){android.util.Log.e("StudyScopeProbe","fixture protocol failed",e);disableSelf();return;}
            probe.postDelayed(this,40);
        }
    };
    @Override protected void onServiceConnected(){
        if(!"nl.lokaal.aiknop".equals(getPackageName())||Build.VERSION.SDK_INT!=35||
            !("ranchu".equals(Build.HARDWARE)||"goldfish".equals(Build.HARDWARE))||
            !Build.PRODUCT.startsWith("sdk")){
            disableSelf();return;
        }
        super.onServiceConnected();
        if(closing||root==null){disableSelf();return;}
        try{write("scope-ready.json",new JSONObject().put("ready",true).put("process",process));}
        catch(Exception e){disableSelf();return;}
        probe.post(tick);
    }
    private static Phone.Entry entry(String pkg){
        String label=A.equals(pkg)?"Routeproef Atlas":"Routeproef Kompas";
        return new Phone.Entry(label,label,pkg,"nl.routeproef.fixture.FixtureActivity");
    }
    private void readRequest() throws Exception{
        File file=new File(getFilesDir(),"scope-request.json");
        if(!file.isFile())return;
        if(file.length()>160||file.length()<10){file.delete();throw new IOException();}
        JSONObject req=new JSONObject(new String(Files.readAllBytes(file.toPath()),StandardCharsets.UTF_8));
        if(!file.delete())throw new IOException();
        String nonce=req.getString("nonce"),v=req.getString("variant");
        if(req.length()!=2||!nonce.matches("[a-f0-9]{32}")||
            !v.matches("bind_a|stale_a|bind_b|same_a|stop_a|wrong_sign_a|restored_a|other_b|fresh_a"))
            throw new IOException();
        busy=true;
        JSONObject data=new JSONObject().put("nonce",nonce).put("variant",v).put("process",process)
            .put("actual_model_calls",0).put("physical_device",false).put("model_link_inactive",!ModelLink.live());
        if(ModelLink.live()||!stopReady()||!direct()||mode!=IDLE||live.active()){
            result(data.put("setup_ok",false));return;
        }
        if("stale_a".equals(v)){
            // Host actually brought the other fixture to the foreground.
            // Retain the previous observation and original pinned window.
            boolean original=savedA!=null&&targetId==savedA.window&&A.equals(targetPackage);
            boolean rootRefused=window(false,A,true)==null;
            result(data.put("setup_ok",savedA!=null).put("original_pin_retained",original)
                .put("stale_root_refused",rootRefused)
                .put("stale_route_refused",savedA!=null&&proof.verify(entry(A),savedA)==null)
                .put("narrow_exact_eligible",proof.exactTarget()));
            return;
        }
        String pkg=("bind_b".equals(v)||"other_b".equals(v))?B:A;
        if(window(true,pkg,true)==null){result(data.put("setup_ok",false));return;}
        final Phone.Entry approved=entry(pkg);
        // This is an inert scanner task descriptor, not a started agent run.
        Live.Run scanTask=new Live.Run("Open "+approved.label+", daarna navigeer naar Collecties.",
            false,false,SystemClock.elapsedRealtime(),true);
        LiveScreen.inspect(this,new Phone.Entry[]{approved},0,scanTask,false,"",false,false,0,true,
            (screen,failure)->{
                try{
                    if(screen==null){result(data.put("setup_ok",false).put("scan_failed",true));return;}
                    if(!pkg.equals(screen.pkg)||screen.window!=targetId||!screen.bounds.equals(targetBounds)){
                        result(data.put("setup_ok",false).put("scan_failed",true));return;
                    }
                    long begin=SystemClock.elapsedRealtimeNanos();
                    boolean exact=proof.exactTarget();
                    long narrowed=SystemClock.elapsedRealtimeNanos();
                    RouteKernel.Scope current=proof.verify(approved,screen);
                    long verified=SystemClock.elapsedRealtimeNanos();
                    data.put("narrow_scope_ns",narrowed-begin).put("route_scope_ns",verified-narrowed);
                    boolean route=current!=null;
                    data.put("setup_ok",true).put("native_scan_ok",true).put("exact_narrow_eligible",exact)
                        .put("route_scope_verified",route).put("no_run_or_model",!live.active()&&!ModelLink.live());
                    if("bind_a".equals(v)||"fresh_a".equals(v)){
                        savedA=screen;keyA=current;
                    }else if("bind_b".equals(v)){
                        keyB=current;
                        data.put("distinct_fixture_keys",keyA!=null&&keyB!=null&&!keyA.equals(keyB));
                    }else if("same_a".equals(v)||"stop_a".equals(v)){
                        data.put("same_fixture_key",keyA!=null&&keyA.equals(current));
                    }else if("other_b".equals(v)){
                        data.put("unrelated_fixture_unaffected",keyB!=null&&keyB.equals(current));
                    }
                    if("bind_a".equals(v)){
                        data.put("wrong_approved_refused",proof.verify(entry(B),screen)==null);
                        Rect old=new Rect(screen.bounds);
                        boolean boundsRefused;
                        try{screen.bounds.offset(1,0);boundsRefused=proof.verify(approved,screen)==null;}
                        finally{screen.bounds.set(old);}
                        data.put("changed_bounds_refused",boundsRefused);
                        SharedPreferences prefs=getSharedPreferences("controls",MODE_PRIVATE);
                        boolean had=prefs.contains("direct"),previous=prefs.getBoolean("direct",true);
                        boolean disabled=prefs.edit().putBoolean("direct",false).commit();
                        boolean exactOff=false,routeOff=false,restored=false;
                        try{
                            exactOff=!proof.exactTarget();routeOff=proof.verify(approved,screen)==null;
                        }finally{
                            SharedPreferences.Editor restore=prefs.edit();
                            if(had)restore.putBoolean("direct",previous);else restore.remove("direct");
                            restored=restore.commit();
                        }
                        data.put("direct_off_refused",disabled&&exactOff&&routeOff&&restored&&direct());
                    }
                    if("stop_a".equals(v)){
                        long epoch=gate.epoch();
                        boolean clicked=stopReady()&&stop.performClick();
                        data.put("actual_stop_clicked",clicked).put("stop_epoch_changed",gate.epoch()!=epoch)
                            .put("stop_cleared_target",targetId<0&&!live.active()&&mode==IDLE)
                            .put("stop_scope_refused",!proof.exactTarget()&&proof.verify(approved,screen)==null);
                    }
                    diagnostics(data,pkg);
                    result(data);
                }catch(Exception e){android.util.Log.e("StudyScopeProbe","scan protocol failed",e);disableSelf();}
            });
    }
    // Independent categorical diagnostics, after the measured scope calls.
    // No package paths, identifiers, certificate bytes or content are logged.
    private void diagnostics(JSONObject data,String pkg) throws Exception{
        try{
            android.os.UserHandle current=android.os.Process.myUserHandle();
            android.os.UserManager users=getSystemService(android.os.UserManager.class);
            android.content.pm.LauncherApps launcher=getSystemService(android.content.pm.LauncherApps.class);
            java.util.List<android.os.UserHandle> up=users==null?null:users.getUserProfiles();
            java.util.List<android.os.UserHandle> lp=launcher==null?null:launcher.getProfiles();
            data.put("user_manager_single",up!=null&&up.size()==1&&current.equals(up.get(0)));
            data.put("launcher_single",lp!=null&&lp.size()==1&&current.equals(lp.get(0)));
            android.content.pm.PackageManager pm=getPackageManager();
            android.content.pm.PackageInfo info=pm.getPackageInfo(pkg,0);
            android.content.pm.ApplicationInfo app=info.applicationInfo;
            data.put("fixture_version_positive",info.getLongVersionCode()>0);
            data.put("fixture_signer_matching",pm.checkSignatures(getPackageName(),pkg)==android.content.pm.PackageManager.SIGNATURE_MATCH);
            String[] uidPackages=app==null?null:pm.getPackagesForUid(app.uid);
            data.put("fixture_unique_uid",uidPackages!=null&&uidPackages.length==1&&pkg.equals(uidPackages[0]));
            data.put("fixture_stamp_valid",users!=null&&app!=null&&new StudyInstallIdentity.Stamp(
                users.getSerialNumberForUser(current),app.uid,info.firstInstallTime,info.lastUpdateTime,
                info.getLongVersionCode(),app.sourceDir).valid());
            data.put("scope_diagnostics_available",true);
        }catch(Exception|LinkageError refused){data.put("scope_diagnostics_available",false);}
    }
    private void result(JSONObject data) throws Exception{
        data.put("model_link_inactive",!ModelLink.live());
        write("scope-result.json",data);
        busy=false;
    }
    private void write(String name,JSONObject data) throws Exception{
        File dst=new File(getFilesDir(),name),part=new File(getFilesDir(),name+".tmp");
        try(FileOutputStream out=new FileOutputStream(part)){out.write(data.toString().getBytes(StandardCharsets.UTF_8));}
        if(!part.renameTo(dst))throw new IOException();
    }
    @Override public void onDestroy(){probe.removeCallbacksAndMessages(null);super.onDestroy();}
}
