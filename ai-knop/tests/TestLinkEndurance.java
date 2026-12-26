package nl.lokaal.aiknop;
import java.io.RandomAccessFile;
import java.nio.ByteBuffer;
import java.nio.channels.FileChannel;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.Locale;
import java.util.regex.*;

/**
 * Drive the production Java encoder, checksum, controller and task lease
 * across an actual unlinked regular file to a separate Python process.
 * FileChannel replaces Android's pread/pwrite. No screen or Android API.
 */
public final class TestLinkEndurance {
    private static void require(boolean ok,String name){if(!ok)throw new AssertionError(name);}
    private static long now(){return System.nanoTime()/1_000_000L;}
    private final ByteBuffer input=ByteBuffer.allocate(LinkFrame.SLOT);
    private final FileChannel file;
    private final RunSignals trail=new RunSignals();
    private final TaskLease lease;
    private final String key,base;
    private final long expiry;
    private int sequence,injected,refused,observed,late;
    private final String[] labels;
    private static final String GOAL="Controleer de volgende kaartbladen en eindig in Atlas";
    private static final Pattern SESSION=Pattern.compile("\"key\":\"([0-9a-f]{32})\",\"expires\":([0-9]+)");
    private static final int[] PADDING={0,640,3741,4101,7769,10992};
    private TestLinkEndurance(FileChannel channel,String[] labels)throws Exception{
        file=channel;this.labels=labels;
        require(file.size()==LinkFrame.OFFSET+LinkFrame.LIMIT+5,"legacy greeting size");
        int length=file.read(input,LinkFrame.OFFSET);
        String greeting=LinkFrame.decode(input.array(),length);
        require(greeting!=null&&greeting.contains("\"kind\":\"hello\""),"hello");
        Matcher m=SESSION.matcher(greeting);require(m.find(),"session");
        key=m.group(1);expiry=Long.parseLong(m.group(2));
        long ttl=expiry-System.currentTimeMillis();
        require(ttl>0&&ttl<=LinkFrame.LIFE,"lease interval");
        lease=new TaskLease(now()+ttl);
        base="{\"v\":1,\"key\":\""+key+"\",\"seq\":";
    }
    private void write(byte[] packet)throws Exception{
        require(file.write(ByteBuffer.wrap(packet),0)==packet.length,"short request");
    }
    private String receive(int seq)throws Exception{
        long deadline=now()+8000;
        String prefix=base.substring(0,base.length()-6)+"\"expires\":"+expiry+",\"seq\":"+seq+",";
        while(now()<deadline){
            input.clear();
            int len=file.read(input,LinkFrame.OFFSET);
            byte[] data=input.array();
            if(LinkFrame.intact(data,len)){
                String s=LinkFrame.decode(data,len);
                if(s!=null&&s.startsWith(prefix)&&!s.contains("\"kind\":\"busy\"")){
                    require(s.contains("\"kind\":\"ready\"")||s.contains("\"kind\":\"decision\""),"reply kind #"+seq);
                    return s;
                }
            }else if(len==LinkFrame.SLOT){
                refused++;
                String apparent=LinkFrame.decode(data,len);
                if(apparent!=null&&apparent.startsWith(prefix)&&apparent.contains("\"index\":2"))observed++;
            }
            Thread.sleep(1);
        }
        throw new AssertionError("reply timeout #"+seq);
    }
    private String exchange(String kind,String body,Live.Run run,boolean damage)throws Exception{
        long t=now();
        require(lease.accept(t,kind,run==null?null:run.id,run==null?0:run.tick,run!=null),"lease "+kind);
        if(t>=lease.until&&run!=null)late++;
        int seq=++sequence;
        String raw=base+seq+",\"kind\":\""+kind+"\""+body+"}";
        byte[] frame=LinkFrame.slot(trail.frame(raw));
        if(damage){
            // A well formed JSON body from two generations, with the old
            // trailer. Only the subsequent original packet may consume a tick.
            byte[] mixed=frame.clone();
            int pos=raw.indexOf("kaartbladen");
            require(pos>0,"synthetic field");
            mixed[5+raw.substring(0,pos).getBytes(StandardCharsets.UTF_8).length]='p';
            require(!LinkFrame.intact(mixed,mixed.length)&&LinkFrame.decode(mixed,mixed.length)!=null,"mixed validation");
            write(mixed);injected++;Thread.sleep(14);
        }
        write(frame);
        return receive(seq);
    }
    private static String option(String label){
        return "{\"type\":\"nav\",\"label\":\""+label+"\"}";
    }
    private void run(int n,int groups,long interval)throws Exception{
        require(exchange("link",",\"client\":31,\"controls\":true,\"capture\":false",null,false)
                .contains("\"live\":1"),"live negotiated");
        long start=now(),duration=lease.until-start+interval;
        Live.Run r=new Live.Run(GOAL,false,false,start,true);
        int tag=r.tag();
        String id=",\"run\":\""+r.id+"\",\"goal\":\""+GOAL+"\",\"apps\":[\"Atlas\"],\"mode\":\"assist\","+
                  "\"vision\":false,\"images\":[],\"task\":true,\"current\":0";
        String last="";
        int group=0;
        long[] times=new long[n];
        for(int i=1;i<=n+1;i++){
            if(i<=n){
                int batch=(int)(((long)i*groups-1)/n);
                if(batch>group){
                    group=batch;
                    long wait=start+duration*batch/(groups-1)-now();
                    if(wait>0)Thread.sleep(wait);
                }
            }
            long t=now();
            require(r.begin(tag,t)&&r.tick==i,"begin "+i);
            if(i==1)trail.add(0,0,RunSignals.LAB);
            else{trail.add(t-start,0,RunSignals.TOUCH);trail.add(t-start,0,RunSignals.CHANGED);}
            trail.add(t-start,0,RunSignals.READ);
            String label=labels[i%labels.length],other=labels[(i+2)%labels.length];
            // Variable valid JSON whitespace crosses one or more page boundaries.
            String body=id+",\"tick\":"+i+",\"options\":["+
                option(label)+","+" ".repeat(PADDING[i%PADDING.length])+option(other)+"],\"last\":\""+last+"\"";
            long ns=System.nanoTime();
            String a=exchange("step",body,r,i%211==3);
            long after=now();
            require(a.contains("\"tick\":"+i+",")&&a.contains("\"run\":\""+r.id+"\"")&&
                    r.receive(tag,r.id,i,after),"response identity "+i);
            if(i>n){
                require(a.contains("\"action\":\"done\"")&&a.contains("\"index\":0,"),"terminal observation");
                break;
            }
            times[i-1]=System.nanoTime()-ns;
            require(a.contains("\"action\":\"choose\"")&&a.contains("\"index\":1,"),"choice "+i);
            Live.Choice opt=new Live.Choice("nav",label,label);
            Live.Decision d=new Live.Decision("choose",1,0,0,"","Verder");
            require(d.allowed(GOAL,Arrays.asList(opt,new Live.Choice("nav",other,other)),false,false),"allowed "+label);
            require(r.reserve(tag,after,"page"+i,opt),"reservation "+i);
            r.progressed(now());
            last="Tik op ‘"+label+"’";
            if(i==1||i%Math.max(1,n/10)==0){
                System.out.printf(Locale.ROOT,"actions %d elapsed_ms %d mixed_requests %d dropped_reads %d post_lease %d%n",
                                  i,now()-start,injected,refused,late);
                System.out.flush();
            }
        }
        require(r.count()==n&&r.tick==n+1,"confirmed count");
        if(n==100000)require(!r.reserve(tag,now(),"extra",new Live.Choice("nav","Menu","Menu")),"100001 blocked");
        require(late>0&&now()>=lease.until&&!lease.accept(now(),"step","other",1,true),"same run only");
        long end=now()-start;
        trail.add(end,0,RunSignals.LAB_OK);
        String stop=",\"count\":"+n+",\"report\":\"keten-gelukt\",\"perf\":["+end+","+(n+1)+","+(n+1)+",0,0,0]"+
                ",\"phases\":["+end+",0,0,0,0,0,0,0,0,0,0,0]";
        require(exchange("stop",stop,null,false).contains("\"kind\":\"ready\""),"closed normally");
        require(lease.redundantStop("")&&!lease.available(now()),"stop once");
        r.stop();require(!r.begin(tag,now())&&injected>0&&observed>0,"final state");
        Arrays.sort(times);
        System.out.printf(Locale.ROOT,"JAVA PASS actions %d reads_rejected %d corrupted_reply_reads %d elapsed_ms %d rtt_ms_50_95_max %.3f %.3f %.3f%n",
            n,refused,observed,end,times[(n-1)/2]/1e6,times[(n-1)*95/100]/1e6,times[n-1]/1e6);
    }
    public static void main(String[] args)throws Exception{
        try(RandomAccessFile pair=new RandomAccessFile(args[0],"rw")){
            new TestLinkEndurance(pair.getChannel(),args[4].split("\\|")).run(
                Integer.parseInt(args[1]),Integer.parseInt(args[2]),Long.parseLong(args[3]));
        }
    }
}
