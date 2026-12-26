package nl.lokaal.aiknop;
import android.graphics.*;
import org.json.JSONObject;
final class PhotoCard {
    final String answer,credit,link,id;
    final Bitmap image;
    PhotoCard(JSONObject response,byte[] jpg)throws Exception{
        id=response.getString("ref");String src=response.getString("source");
        link=PhotoRequest.link(src,id);
        answer=response.getString("answer");
        String maker=response.getString("creator"),license=response.getString("license");
        if(!Assistant.clean(maker,180)||!Assistant.clean(license,70))throw new IllegalArgumentException();
        credit=maker+"  ·  "+license+"  ·  "+("cleveland".equals(src)?"Cleveland Museum of Art":"commons".equals(src)?"Wikimedia Commons":"Openverse");
        BitmapFactory.Options size=new BitmapFactory.Options();size.inJustDecodeBounds=true;
        BitmapFactory.decodeByteArray(jpg,0,jpg.length,size);
        if(!"image/jpeg".equals(size.outMimeType)||size.outWidth<96||size.outHeight<96||
           size.outWidth>1800||size.outHeight>1800||size.outWidth*size.outHeight>2100000)throw new IllegalArgumentException();
        image=BitmapFactory.decodeByteArray(jpg,0,jpg.length);
        if(image==null)throw new IllegalArgumentException();
    }
}
