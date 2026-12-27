package nl.lokaal.aiknop;

import android.content.pm.ApplicationInfo;
import android.content.pm.LauncherApps;
import android.content.pm.PackageInfo;
import android.content.pm.PackageManager;
import android.os.Looper;
import android.os.Process;
import android.os.UserHandle;
import android.os.UserManager;
import android.view.accessibility.AccessibilityNodeInfo;
import java.util.List;

/** Study-only scope adapter for two independently built synthetic fixture packages.
 * Compiled only by the explicitly selected unsigned study recipe. Not a general
 * app/profile resolver: visible profile APIs may omit inaccessible users. The
 * independent operator must establish one dedicated Android user separately.
 * All package checks are local, with no additional permissions or persistence. */
final class StudyScope implements RouteKernelBridge.ScopeProof {
    private final Controls c;
    private final StudyInstallIdentity identities=new StudyInstallIdentity();
    StudyScope(Controls service){c=service;}
    private static boolean sole(List<UserHandle> profiles,UserHandle current){
        return profiles!=null&&profiles.size()==1&&current.equals(profiles.get(0));
    }
    private boolean owner(){
        return Looper.myLooper()==Looper.getMainLooper()&&
            "nl.lokaal.aiknop".equals(c.getPackageName())&&c.stopReady()&&c.direct()&&
            c.targetId>=0;
    }
    private StudyInstallIdentity.Stamp installed(String pkg){
        try{
            UserManager users=c.getSystemService(UserManager.class);
            LauncherApps launcher=c.getSystemService(LauncherApps.class);
            UserHandle current=Process.myUserHandle();
            if(users==null||launcher==null||!sole(users.getUserProfiles(),current)||
                !sole(launcher.getProfiles(),current))return null;
            long serial=users.getSerialNumberForUser(current);
            PackageManager pm=c.getPackageManager();
            PackageInfo info=pm.getPackageInfo(pkg,0);
            ApplicationInfo app=info.applicationInfo;
            if(!pkg.equals(info.packageName)||app==null||!pkg.equals(app.packageName)||!app.enabled||
                app.uid<=0||app.uid==Process.myUid()||!UserHandle.getUserHandleForUid(app.uid).equals(current)||
                pm.checkSignatures(c.getPackageName(),pkg)!=PackageManager.SIGNATURE_MATCH)return null;
            String[] uidPackages=pm.getPackagesForUid(app.uid);
            if(uidPackages==null||uidPackages.length!=1||!pkg.equals(uidPackages[0]))return null;
            return new StudyInstallIdentity.Stamp(serial,app.uid,info.firstInstallTime,
                info.lastUpdateTime,info.getLongVersionCode(),app.sourceDir);
        }catch(Exception|LinkageError refused){return null;}
    }
    private StudyInstallIdentity.Stamp bound(String pkg){
        int code=StudyInstallIdentity.fixture(pkg);
        if(code==0||!owner()||!pkg.equals(c.targetPackage))return null;
        StudyInstallIdentity.Stamp stamp=installed(pkg);
        return identities.accept(code,stamp)?stamp:null;
    }
    // Existing exact-read source refresh, window, privacy, and STOP checks
    // are still required. This only narrows admission to a signed fixture.
    boolean exactTarget(){
        String pkg=c.targetPackage;
        return StudyInstallIdentity.fixture(pkg)!=0&&bound(pkg)!=null;
    }
    @Override public RouteKernel.Scope verify(Phone.Entry approved,LiveScreen actual){
        if(approved==null||approved.pkg==null||actual==null||actual.bounds==null||!DirectAccess.ordinary(approved)||
            !approved.pkg.equals(actual.pkg)||actual.window!=c.targetId||
            !actual.bounds.equals(c.targetBounds))return null;
        String pkg=approved.pkg;
        StudyInstallIdentity.Stamp before=bound(pkg);
        if(before==null)return null;
        AccessibilityNodeInfo root=c.window(false,pkg,true);
        if(root==null||root.getWindowId()!=actual.window||root.getPackageName()==null||
            !pkg.contentEquals(root.getPackageName())||!root.isVisibleToUser()||
            actual.window!=c.targetId||!actual.bounds.equals(c.targetBounds))return null;
        StudyInstallIdentity.Stamp after=bound(pkg);
        if(!before.same(after))return null;
        return new RouteKernel.Scope(StudyInstallIdentity.fixture(pkg),before.serial+1,before.last);
    }
}
