package nl.routeproef.peer;

import android.content.ContentProvider;
import android.content.ContentValues;
import android.database.Cursor;
import android.net.Uri;
import android.os.ParcelFileDescriptor;
import java.io.File;
import java.io.FileNotFoundException;

/** Non-exported fixture provider. Only one regular app-private file, one
 * URI capability, and the isolated agent package are accepted. */
public final class PeerProvider extends ContentProvider {
    @Override public boolean onCreate(){return getContext()!=null&&PeerActivity.emulator(getContext());}
    @Override public ParcelFileDescriptor openFile(Uri uri,String mode)throws FileNotFoundException{
        if(getContext()==null||!PeerActivity.emulator(getContext())||!"rw".equals(mode)||
           !PeerActivity.AGENT.equals(getCallingPackage()))throw new FileNotFoundException("fixture scope");
        android.content.SharedPreferences prefs=getContext().getSharedPreferences("peer",0);
        String key=prefs.getString("key","");
        if(!key.matches("[a-f0-9]{32}")||!PeerActivity.uri(key).equals(uri)||
           prefs.getLong("expires",0)<=System.currentTimeMillis())throw new FileNotFoundException("fixture capability");
        File file=new File(getContext().getFilesDir(),PeerActivity.FILENAME);
        if(!file.isFile())throw new FileNotFoundException("fixture file");
        return ParcelFileDescriptor.open(file,ParcelFileDescriptor.MODE_READ_WRITE);
    }
    @Override public String getType(Uri uri){return "application/octet-stream";}
    @Override public Cursor query(Uri u,String[] p,String s,String[] a,String order){throw new UnsupportedOperationException();}
    @Override public Uri insert(Uri u,ContentValues v){throw new UnsupportedOperationException();}
    @Override public int delete(Uri u,String s,String[] a){throw new UnsupportedOperationException();}
    @Override public int update(Uri u,ContentValues v,String s,String[] a){throw new UnsupportedOperationException();}
}
