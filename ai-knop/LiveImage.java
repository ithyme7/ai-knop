package nl.lokaal.aiknop;
import android.accessibilityservice.AccessibilityService;
import android.accessibilityservice.AccessibilityServiceInfo;
import android.graphics.*;
import android.hardware.HardwareBuffer;
import android.os.*;
import java.io.ByteArrayOutputStream;
import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicBoolean;

/** One explicitly shared application window. No display-wide fallback, no
 * image files. Buffers belong to this request only and are released on error. */
final class LiveImage {
    interface Callback {void done(Frames f,int[] sample,String problem);}
    private static final Handler ui=new Handler(Looper.getMainLooper());
    private static final ExecutorService worker=Executors.newSingleThreadExecutor();
    private static final AtomicBoolean busy=new AtomicBoolean();
    static boolean available(Controls c){
        if(Build.VERSION.SDK_INT<34)return false;
        try{return (c.getServiceInfo().getCapabilities()&AccessibilityServiceInfo.CAPABILITY_CAN_TAKE_SCREENSHOT)!=0;}
        catch(RuntimeException e){return false;}
    }
    static void take(Controls c,int target,Rect bounds,List<Rect> masks,Runnable acquired,Callback reply){
        if(!available(c)||!c.stopReady()||target<0){reply.done(null,null,"Vensterbeeld is niet beschikbaar. Kies Alleen knoppen.");return;}
        if(!busy.compareAndSet(false,true)){reply.done(null,null,"Eén beeld wordt nog verwerkt.");return;}
        AtomicBoolean finished=new AtomicBoolean();
        Runnable timeout=()->{
            if(finished.compareAndSet(false,true)){
                busy.set(false);reply.done(null,null,"Het vensterbeeld duurde te lang. Probeer opnieuw.");
            }
        };
        ui.postDelayed(timeout,4200);
        try{
            c.takeScreenshotOfWindow(target,worker,new AccessibilityService.TakeScreenshotCallback(){
                private void finish(Frames f,int[] sample,String message){
                    if(!finished.compareAndSet(false,true)){if(f!=null)f.clear();return;}
                    ui.removeCallbacks(timeout);busy.set(false);ui.post(()->reply.done(f,sample,message));
                }
                public void onFailure(int error){
                    if(error==AccessibilityService.ERROR_TAKE_SCREENSHOT_INTERVAL_TIME_SHORT||
                       error==AccessibilityService.ERROR_TAKE_SCREENSHOT_INTERNAL_ERROR){
                        finish(null,null,"Android verwerkt het vensterbeeld nog.");return;
                    }
                    finish(null,null,error==AccessibilityService.ERROR_TAKE_SCREENSHOT_SECURE_WINDOW?
                        "Deze app beschermt dit venster. Live is gestopt.":"Android kon dit venster niet delen. Probeer Alleen knoppen.");
                }
                public void onSuccess(AccessibilityService.ScreenshotResult result){
                    Frames frames=new Frames();
                    Bitmap full=null,hardware=null,scaled=null;
                    try(HardwareBuffer buffer=result.getHardwareBuffer()){
                        if(finished.get())return;
                        ui.post(()->{if(!finished.get())acquired.run();});
                        hardware=Bitmap.wrapHardwareBuffer(buffer,result.getColorSpace());
                        if(hardware==null||bounds.width()<1||bounds.height()<1)throw new IllegalStateException();
                        int w=hardware.getWidth(),h=hardware.getHeight();
                        if(w<32||h<32||(long)w*h>16000000||
                           Math.abs(w*(double)bounds.height()/(h*(double)bounds.width())-1)>.14)
                            throw new IllegalStateException();
                        frames.windowWidth=w;frames.windowHeight=h;
                        full=hardware.copy(Bitmap.Config.ARGB_8888,true);
                        if(full==null)throw new IllegalStateException();
                        Canvas canvas=new Canvas(full);
                        Paint cover=new Paint();cover.setColor(0xff102737);
                        for(Rect r:masks){
                            canvas.drawRect((r.left-bounds.left)*w/(float)bounds.width()-12,(r.top-bounds.top)*h/(float)bounds.height()-12,
                                (r.right-bounds.left)*w/(float)bounds.width()+12,(r.bottom-bounds.top)*h/(float)bounds.height()+12,cover);
                        }
                        int[] sample=null;
                        for(int max:new int[]{1280,1040,800,600}){
                            int[] sz=MediaPlan.size(w,h,max);
                            scaled=Bitmap.createScaledBitmap(full,sz[0],sz[1],true);
                            if(sample==null){
                                Bitmap tiny=Bitmap.createScaledBitmap(scaled,20,32,true);
                                sample=new int[640];tiny.getPixels(sample,0,20,0,0,20,32);
                                if(tiny!=scaled)tiny.recycle();
                            }
                            ByteArrayOutputStream bytes=new ByteArrayOutputStream(95000);
                            if(!scaled.compress(Bitmap.CompressFormat.JPEG,78,bytes))throw new IllegalStateException();
                            if(scaled!=full)scaled.recycle();scaled=null;
                            if(bytes.size()<=MediaPlan.MAX_BYTES){frames.images.add(bytes.toByteArray());break;}
                        }
                        if(frames.images.size()!=1)throw new IllegalStateException();
                        finish(frames,sample,null);
                    }catch(RuntimeException|OutOfMemoryError e){
                        frames.clear();finish(null,null,"Dit venster kon niet veilig worden verwerkt.");
                    }finally{
                        if(scaled!=null&&scaled!=full)scaled.recycle();
                        if(full!=null)full.recycle();
                        if(hardware!=null)hardware.recycle();
                    }
                }
            });
        }catch(RuntimeException e){
            if(finished.compareAndSet(false,true)){
                ui.removeCallbacks(timeout);busy.set(false);reply.done(null,null,"Android staat dit vensterbeeld niet toe.");
            }
        }
    }
}
