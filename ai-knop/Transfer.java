package nl.lokaal.aiknop;
import android.content.*;
import android.content.pm.ProviderInfo;
import android.net.Uri;
import android.provider.DocumentsContract;
import java.io.*;

final class Transfer {
 static final String ACTION="nl.lokaal.aiknop.VOORSTEL";
 static String read(Context c,Intent i)throws IOException{
  Uri u=i.getData();
  final String authority="com.termux.documents";
  if(!ACTION.equals(i.getAction()) || u==null || !"content".equals(u.getScheme()) ||
    !authority.equals(u.getAuthority()) || (i.getFlags()&Intent.FLAG_GRANT_READ_URI_PERMISSION)==0)
   throw new IOException("Geen leesrecht");
  ProviderInfo p=c.getPackageManager().resolveContentProvider(authority,0);
  if(p==null||!"com.termux".equals(p.packageName))throw new IOException("Termux ontbreekt");
  String path=DocumentsContract.getDocumentId(u);
  if(!Proposal.allowedPath(path) || !DocumentsContract.buildDocumentUri(authority,path).equals(u))
   throw new IOException("Onbekend document");
  try(InputStream in=c.getContentResolver().openInputStream(u)){
   if(in==null)throw new IOException("Geen document");
   return Proposal.read(in,System.currentTimeMillis());
  }
 }
}
