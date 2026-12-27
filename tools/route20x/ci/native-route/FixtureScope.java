package nl.lokaal.aiknop;

import android.content.Context;
import android.content.pm.*;
import android.os.*;
import android.view.accessibility.AccessibilityNodeInfo;
import java.util.List;

/** Only the dedicated CI AVD can instantiate this proof provider. The
 * host also rejects every emulator with multiple Android users/profiles.
 * Not a production profile resolver; never enables the user's real app. */
final class FixtureScope implements RouteKernelBridge.ScopeProof {
    private static final String APP="nl.routeproef.atlas";
    private final Controls c;
    private PackageInfo installed;
    private long serial=-1;
    FixtureScope(Controls service){c=service;}
    @Override public RouteKernel.Scope verify(Phone.Entry approved,LiveScreen actual){
        if(Looper.myLooper()!=Looper.getMainLooper()||
            !"nl.routeproef.agent".equals(c.getPackageName())||Build.VERSION.SDK_INT!=35||
            !("ranchu".equals(Build.HARDWARE)||"goldfish".equals(Build.HARDWARE))||
            !Build.PRODUCT.startsWith("sdk")||approved==null||actual==null||
            !APP.equals(approved.pkg)||!APP.equals(actual.pkg)||actual.window!=c.targetId||
            !actual.bounds.equals(c.targetBounds)||!APP.equals(c.targetPackage)||!c.stopReady())return null;
        try{
            UserManager users=c.getSystemService(UserManager.class);
            UserHandle current=android.os.Process.myUserHandle();
            List<UserHandle> profiles=users.getUserProfiles();
            if(profiles.size()!=1||!profiles.get(0).equals(current))return null;
            long actualSerial=users.getSerialNumberForUser(current);
            if(actualSerial<0||actualSerial==Long.MAX_VALUE)return null;
            PackageManager pm=c.getPackageManager();
            PackageInfo info=pm.getPackageInfo(APP,0);
            if(info.applicationInfo==null||info.applicationInfo.uid<=0||
                !UserHandle.getUserHandleForUid(info.applicationInfo.uid).equals(current)||
                pm.checkSignatures(c.getPackageName(),APP)!=PackageManager.SIGNATURE_MATCH||
                info.firstInstallTime<=0||info.lastUpdateTime<=0||info.applicationInfo.sourceDir==null)return null;
            AccessibilityNodeInfo root=c.window(false,APP,true);
            if(root==null||root.getWindowId()!=actual.window||root.getPackageName()==null||
                !APP.contentEquals(root.getPackageName()))return null;
            if(installed==null){installed=info;serial=actualSerial;}
            if(serial!=actualSerial||installed.applicationInfo.uid!=info.applicationInfo.uid||
                installed.firstInstallTime!=info.firstInstallTime||installed.lastUpdateTime!=info.lastUpdateTime||
                installed.getLongVersionCode()!=info.getLongVersionCode()||
                !installed.applicationInfo.sourceDir.equals(info.applicationInfo.sourceDir))return null;
            // UID is only an in-process fixture key after verifying one
            // profile, actual root, same signer and immutable install identity.
            // No package hash, persistent profile token or real account.
            return new RouteKernel.Scope(info.applicationInfo.uid,serial+1,info.lastUpdateTime);
        }catch(Exception|LinkageError refused){return null;}
    }
}
