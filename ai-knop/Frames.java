package nl.lokaal.aiknop;
import android.content.ContentResolver;
import android.graphics.*;
import android.media.MediaMetadataRetriever;
import android.net.Uri;
import java.io.*;
import java.util.*;

final class Frames {
    final List<byte[]> images=new ArrayList<>();
    final List<Bitmap> thumbs=new ArrayList<>();
    private boolean video;
    // Dimensions before cropping/scaling, local only. Live window captures
    // use these to align the editable-field mask with Android coordinates.
    int windowWidth,windowHeight;
    String title(){return video?"Video  ·  "+images.size()+" beelden zonder geluid":"Foto of screenshot  ·  1 beeld";}
    void clear(){
        for(byte[] b:images)Arrays.fill(b,(byte)0);
        images.clear();thumbs.clear();
    }
    private void add(Bitmap source)throws IOException{
        if(source==null)throw new IOException();
        Bitmap image=source;
        try{
            for(int max:new int[]{1440,1080,768,512}){
                int[] size=MediaPlan.size(image.getWidth(),image.getHeight(),max);
                Bitmap next=Bitmap.createScaledBitmap(image,size[0],size[1],true);
                if(next!=image)image.recycle();
                image=next;
                ByteArrayOutputStream out=new ByteArrayOutputStream();
                if(!image.compress(Bitmap.CompressFormat.JPEG,84,out))throw new IOException();
                if(out.size()>MediaPlan.MAX_BYTES)continue;
                images.add(out.toByteArray());
                int[] th=MediaPlan.size(image.getWidth(),image.getHeight(),320);
                Bitmap thumb=Bitmap.createScaledBitmap(image,th[0],th[1],true);
                thumbs.add(thumb==image?thumb.copy(Bitmap.Config.ARGB_8888,false):thumb);
                return;
            }
            throw new IOException();
        }finally{image.recycle();}
    }
    static Frames prepare(ContentResolver resolver,Uri uri,String type)throws Exception{
        Frames out=new Frames();
        try{
            if(type.startsWith("image/")){
                out.add(ImageDecoder.decodeBitmap(ImageDecoder.createSource(resolver,uri),(decoder,info,src)->{
                    int[] s=MediaPlan.size(info.getSize().getWidth(),info.getSize().getHeight(),1440);
                    decoder.setTargetSize(s[0],s[1]);decoder.setAllocator(ImageDecoder.ALLOCATOR_SOFTWARE);
                }));
            }else if(type.startsWith("video/")){
                out.video=true;
                try(android.content.res.AssetFileDescriptor asset=resolver.openAssetFileDescriptor(uri,"r");
                    MediaMetadataRetriever video=new MediaMetadataRetriever()){
                    if(asset==null||asset.getLength()>300L*1024*1024)throw new IOException();
                    if(asset.getDeclaredLength()<0)video.setDataSource(asset.getFileDescriptor());
                    else video.setDataSource(asset.getFileDescriptor(),asset.getStartOffset(),asset.getDeclaredLength());
                    long duration=Long.parseLong(video.extractMetadata(MediaMetadataRetriever.METADATA_KEY_DURATION));
                    int w=Integer.parseInt(video.extractMetadata(MediaMetadataRetriever.METADATA_KEY_VIDEO_WIDTH));
                    int h=Integer.parseInt(video.extractMetadata(MediaMetadataRetriever.METADATA_KEY_VIDEO_HEIGHT));
                    int[] size=MediaPlan.size(w,h,1080);
                    for(long t:MediaPlan.samples(duration)){
                        if(Thread.interrupted())throw new InterruptedIOException();
                        out.add(video.getScaledFrameAtTime(t,MediaMetadataRetriever.OPTION_CLOSEST,size[0],size[1]));
                    }
                }
            }else throw new IOException();
            return out;
        }catch(Exception e){out.clear();throw e;}
    }
}
