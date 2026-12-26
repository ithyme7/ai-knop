package nl.lokaal.aiknop;

import android.os.*;
import android.system.Os;
import java.io.File;
import java.util.Arrays;

/** On-device timing on a disposable, unlinked file. No app, task or model data. */
public final class ReplyTrial {
    private final Handler ui=new Handler(Looper.myLooper());
    private final ParcelFileDescriptor reader, writer;
    private final ReplyWake wake=new ReplyWake(ui);
    private final long[][] lag=new long[4][20];
    private int turn;
    private long written;
    private boolean sent;
    private ReplyTrial(File dir) throws Exception {
        File f=File.createTempFile("reply-", ".tmp",dir);
        reader=ParcelFileDescriptor.open(f, ParcelFileDescriptor.MODE_READ_ONLY);
        writer=ParcelFileDescriptor.open(f, ParcelFileDescriptor.MODE_READ_WRITE);
        if(!f.delete())throw new AssertionError();
        wake.watch(reader.getFd());
    }
    private void next(){
        if(turn==80){
            wake.schedule(()->{throw new AssertionError("STOP");},8);
            wake.cancel();
            write(turn);
            ui.postDelayed(this::finish,50);
            return;
        }
        sent=false;
        int n=turn;
        int delay=(turn%4<2)?85:190;
        Runnable read=new Runnable(){
            @Override public void run(){
                if(n!=turn)throw new AssertionError("duplicate callback");
                byte[] b=new byte[1];
                try{
                    int k=Os.pread(reader.getFileDescriptor(),b,0,1,0);
                    if(k!=1||b[0]!=(byte)n||!sent){
                        if((n&1)==0)ui.postDelayed(this,delay);else wake.schedule(this,delay);
                        return;
                    }
                }catch(Exception e){throw new AssertionError(e);}
                lag[n%4][n/4]=(SystemClock.elapsedRealtimeNanos()-written)/1000L;
                ++turn;ui.post(ReplyTrial.this::next);
            }
        };
        if((n&1)==0)ui.postDelayed(read,delay);else wake.schedule(read,delay);
        ui.postDelayed(()->write(n),8+(n/4*23)%(delay-18));
    }
    private void write(int n){
        try{
            written=SystemClock.elapsedRealtimeNanos();
            if(Os.pwrite(writer.getFileDescriptor(),new byte[]{(byte)n},0,1,0)!=1)throw new AssertionError();
            sent=true;
        }catch(Exception e){throw new AssertionError(e);}
    }
    private void finish(){
        wake.close();
        try{reader.close();writer.close();}catch(Exception e){throw new AssertionError(e);}
        for(int i=0;i<4;i++){
            long[] v=lag[i];Arrays.sort(v);
            System.out.println((i<2?"live":"text")+" "+(i%2==0?"timer":"event")+
                " n=20 us median="+(v[9]+v[10])/2+" p95="+v[18]+" max="+v[19]);
        }
        System.out.println("OK | 80 exact reads, STOP, unlinked private file");
        Looper.myLooper().quit();
    }
    public static void main(String[] args) throws Exception {
        Looper.prepare();
        new ReplyTrial(new File(args[0])).next();
        Looper.loop();
        System.exit(0); // Standalone test VM owns the FileObserver thread.
    }
}
