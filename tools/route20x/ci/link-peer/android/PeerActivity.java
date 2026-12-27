package nl.routeproef.peer;

import android.app.Activity;
import android.content.ClipData;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.DocumentsContract;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import org.json.JSONObject;

/** Synthetic protocol fixture. No shell, actual Termux functionality,
 * external path, network, model or account access. Never distributed. */
public final class PeerActivity extends Activity {
    static final String AGENT="nl.routeproef.agent";
    static final String AUTHORITY="com.termux.documents";
    static final String FILENAME="route-fixture.bin";
    static boolean emulator(android.content.Context ctx){
        return "com.termux".equals(ctx.getPackageName())&&Build.VERSION.SDK_INT==35&&
            ("ranchu".equals(Build.HARDWARE)||"goldfish".equals(Build.HARDWARE))&&Build.PRODUCT.startsWith("sdk");
    }
    static String document(String key){
        return "/data/data/com.termux/files/home/.local/share/ai/vraag-"+key+".bin";
    }
    static Uri uri(String key){return DocumentsContract.buildDocumentUri(AUTHORITY,document(key));}
    @Override protected void onCreate(Bundle state){
        super.onCreate(state);
        if(!emulator(this)){finish();return;}
        try{
            byte[] random=new byte[16];new SecureRandom().nextBytes(random);
            StringBuilder key=new StringBuilder(32);
            for(byte b:random)key.append(String.format(java.util.Locale.ROOT,"%02x",b&255));
            String k=key.toString();
            long expires=System.currentTimeMillis()+600000;
            JSONObject hello=new JSONObject().put("v",1).put("kind","hello").put("seq",0).put("key",k).put("expires",expires);
            byte[] raw=hello.toString().getBytes(StandardCharsets.UTF_8);
            try(RandomAccessFile f=new RandomAccessFile(new File(getFilesDir(),FILENAME),"rw")){
                f.setLength(0);f.setLength(16384+12288+5);f.seek(16384);
                f.write(String.format(java.util.Locale.ROOT,"%05d",raw.length).getBytes(StandardCharsets.US_ASCII));f.write(raw);
            }
            if(!getSharedPreferences("peer",MODE_PRIVATE).edit().putString("key",k).putLong("expires",expires).commit())
                throw new IOException("fixture state");
            File metadata=new File(getFilesDir(),"peer.json");
            try(FileOutputStream f=new FileOutputStream(metadata)){
                f.write(new JSONObject().put("key",k).put("expires",expires).toString().getBytes(StandardCharsets.UTF_8));
            }
            Uri doc=uri(k);
            int flags=Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_WRITE_URI_PERMISSION;
            Intent launch=new Intent("nl.lokaal.aiknop.KOPPEL");
            launch.setClassName(AGENT,"nl.lokaal.aiknop.Main");
            launch.setData(doc);launch.setClipData(ClipData.newRawUri("Synthetic fixture link",doc));launch.addFlags(flags);
            grantUriPermission(AGENT,doc,flags);
            startActivity(launch);
            android.util.Log.i("RoutePeerFixture","synthetic connection intent sent");
        }catch(Exception e){android.util.Log.e("RoutePeerFixture","synthetic connection could not start",e);}
        finish();
    }
}
