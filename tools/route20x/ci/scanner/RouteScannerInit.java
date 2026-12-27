package nl.lokaal.aiknop;
import android.app.Activity;
import android.os.Build;
import android.os.Bundle;

/** Only marks the freshly installed test package as launched on the owned
 * emulator so Android can bind the scanner accessibility service. */
public final class RouteScannerInit extends Activity {
    @Override protected void onCreate(Bundle state){
        super.onCreate(state);
        if("nl.routeproef.scanner".equals(getPackageName())&&Build.VERSION.SDK_INT==35&&
           ("ranchu".equals(Build.HARDWARE)||"goldfish".equals(Build.HARDWARE))&&Build.PRODUCT.startsWith("sdk")){
            android.util.Log.i("RouteScannerSmoke","test package launch "+Build.HARDWARE+" "+Build.PRODUCT);
        }
        finish();
    }
}
