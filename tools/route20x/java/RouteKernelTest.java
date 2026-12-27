package route20x;

import static route20x.RouteKernel.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;

public final class RouteKernelTest {
    private static int tests;
    static final class Fixture {
        long now=100;
        final Scope scope=new Scope(1,1,1);
        final Intent intent=new Intent(scope,5);
        final Owner owner=new Owner(()->now);
        Object generation=new Object();
        int tick=1;
        Frame current;
        int taps;
        Fixture() { current=frame(1,1,8); }
        Frame frame(int t,int... controls) {
            return new Frame(scope,generation,42,t,controls,true,false,true,true);
        }
        Frame evidence(int t) { return new Frame(scope,generation,42,t,new int[0],true,true,true,true); }
        boolean train() { return trainPath(1,4,5); }
        boolean trainPath(int... path) {
            generation=new Object(); tick=1; current=frame(tick,path[0],8);
            Training tr=owner.beginTraining(intent,current);
            if (tr==null) return false;
            int[] ticks=new int[path.length];
            for (int i=0;i<path.length;i++) {
                ticks[i]=tick;
                Frame after=i+1<path.length?frame(++tick,path[i+1],8):evidence(++tick);
                if (!owner.train(tr,Receipt.acceptedByTrustedAdapter(current,path[i]),after,8)) return false;
                current=after;
            }
            return owner.finishTraining(tr,new Proof(tr.token,tick,true,ticks));
        }
        Task begin() {
            generation=new Object(); tick=1; current=frame(tick,1,8);
            return owner.begin(intent,current);
        }
        Receipt dispatch(Task task) {
            Permit permit=owner.prepare(task);
            if (permit==null) return null;
            return owner.dispatch(permit,()->current,(f,a,m)->{
                yes(a==f.index(controlFor(tick)) && m==f.index(8),"fresh control");
                taps++; return true;
            });
        }
        int controlFor(int t) { return new int[]{1,4,5}[t-1]; }
    }
    static void yes(boolean condition,String name) {
        if (!condition) throw new AssertionError(name);
    }
    static void test(String name,Runnable body) {
        body.run(); tests++; System.out.println("PASS "+name);
    }
    public static void main(String[] args) {
        test("proved route, permuted final scan, independent evidence handoff",()->{
            Fixture f=new Fixture(); yes(f.train(),"train"); Task t=f.begin(); yes(t!=null,"task");
            Permit p=f.owner.prepare(t);
            Frame reordered=f.frame(1,8,1);
            Receipt r=f.owner.dispatch(p,()->reordered,(frame,action,marker)->{
                yes(action==2 && marker==1,"reacquire reordered controls");f.taps++;return true;
            });
            yes(r!=null,"first");yes(f.owner.dispatch(p,()->reordered,(a,b,c)->true)==null,"no duplicate");
            f.current=f.frame(++f.tick,4,8); yes(f.owner.observe(t,r,f.current)==CONTINUE,"next");
            r=f.dispatch(t); yes(r!=null,"second");f.current=f.frame(++f.tick,5,8);
            yes(f.owner.observe(t,r,f.current)==CONTINUE,"next2");
            r=f.dispatch(t);yes(r!=null,"third");f.current=f.evidence(++f.tick);
            yes(f.owner.observe(t,r,f.current)==VERIFY,"verify not success");
            yes(f.owner.prepare(t)==null && f.taps==3,"closed");
        });
        test("whole-route suffix lookup",()->{
            Fixture f=new Fixture();yes(f.train(),"train");
            f.generation=new Object();f.current=f.frame(1,4,8);
            Task t=f.owner.begin(f.intent,f.current);yes(t!=null,"suffix");
            Permit p=f.owner.prepare(t);
            Receipt r=f.owner.dispatch(p,()->f.current,(s,a,m)->a==1&&m==2);
            yes(r!=null,"suffix first");
            yes(f.owner.observe(t,r,f.frame(2,5,8))==CONTINUE,"suffix second");
        });
        test("unproved route cannot be learned",()->{
            Fixture f=new Fixture(); Training tr=f.owner.beginTraining(f.intent,f.current);
            yes(!f.owner.finishTraining(tr,new Proof(tr.token,1,true,new int[0])),"no final evidence");
            yes(f.owner.available(f.intent,f.current)==0,"empty");
        });
        test("proof from another task is rejected",()->{
            Fixture f=new Fixture(); f.current=f.frame(1,5,8); Training tr=f.owner.beginTraining(f.intent,f.current);
            yes(f.owner.train(tr,Receipt.acceptedByTrustedAdapter(f.current,5),f.evidence(2),8),"record");
            yes(!f.owner.finishTraining(tr,new Proof(new Object(),2,true,new int[]{1})),"token");
        });
        test("wrong contributing ticks rejected",()->{
            Fixture f=new Fixture(); f.current=f.frame(1,5,8); Training tr=f.owner.beginTraining(f.intent,f.current);
            yes(f.owner.train(tr,Receipt.acceptedByTrustedAdapter(f.current,5),f.evidence(2),8),"record");
            yes(!f.owner.finishTraining(tr,new Proof(tr.token,2,true,new int[]{2})),"ticks");
        });
        test("scope, profile and version isolation",()->{
            Fixture f=new Fixture();yes(f.train(),"train"); f.begin();
            for (Scope s:new Scope[]{new Scope(2,1,1),new Scope(1,2,1),new Scope(1,1,2)}) {
                Frame changed=new Frame(s,f.generation,42,1,new int[]{1,8},true,false,true,true);
                yes(f.owner.begin(new Intent(s,5),changed)==null,"scope");
            }
        });
        test("STOP before final dispatch",()->{
            Fixture f=new Fixture();yes(f.train(),"train");Task t=f.begin();Permit p=f.owner.prepare(t);
            f.owner.stop();
            yes(f.owner.dispatch(p,()->f.current,(a,b,c)->{f.taps++;return true;})==null && f.taps==0,"stop");
        });
        test("STOP during final scanner revokes permit",()->{
            Fixture f=new Fixture();yes(f.train(),"train");Task t=f.begin();Permit p=f.owner.prepare(t);
            yes(f.owner.dispatch(p,()->{f.owner.stop();return f.current;},(a,b,c)->{f.taps++;return true;})==null
                    && f.taps==0,"reentrant stop");
        });
        test("memory erase revokes in-flight and training",()->{
            Fixture f=new Fixture();yes(f.train(),"train");Task t=f.begin();Permit p=f.owner.prepare(t);
            f.owner.invalidate(true);
            yes(f.owner.dispatch(p,()->f.current,(a,b,c)->true)==null,"erased permit");
            yes(f.owner.available(f.intent,f.current)==0,"erased memory");
            Training tr=f.owner.beginTraining(f.intent,f.current);f.owner.invalidate(false);
            yes(!f.owner.finishTraining(tr,new Proof(tr.token,1,true,new int[0])),"erased training");
        });
        test("changed final frame rejected, no blind coordinate reuse",()->{
            for (int mode=0;mode<7;mode++) {
                Fixture f=new Fixture();yes(f.train(),"train");Task t=f.begin();Permit p=f.owner.prepare(t);
                final Frame[] frames={
                    new Frame(f.scope,new Object(),42,1,new int[]{1,8},true,false,true,true),
                    new Frame(f.scope,f.generation,43,1,new int[]{1,8},true,false,true,true),
                    f.frame(2,1,8),f.frame(1,1,8,1),
                    new Frame(f.scope,f.generation,42,1,new int[]{1,8},true,false,false,true),
                    new Frame(f.scope,f.generation,42,1,new int[]{1,8},true,false,true,false),
                    f.evidence(1)
                };
                final int i=mode;
                yes(f.owner.dispatch(p,()->frames[i],(a,b,c)->{f.taps++;return true;})==null && f.taps==0,"bad frame "+i);
            }
        });
        test("unknown actuator effect cannot cause retry",()->{
            Fixture f=new Fixture();yes(f.train(),"train");Task t=f.begin();Permit p=f.owner.prepare(t);
            yes(f.owner.dispatch(p,()->f.current,(a,b,c)->{throw new RuntimeException("uncertain");})==null,"error");
            yes(f.owner.prepare(t)==null,"no retry");
        });
        test("separate accepted receipt needed for causal next frame",()->{
            Fixture f=new Fixture();yes(f.train(),"train");Task t=f.begin();Receipt r=f.dispatch(t);
            yes(r!=null,"accepted");
            yes(f.owner.prepare(t)==null,"wait for observation");
            Receipt forged=Receipt.acceptedByTrustedAdapter(f.current,1);
            yes(f.owner.observe(t,forged,f.frame(2,4,8))==FALLBACK,"forged");
            yes(f.owner.prepare(t)==null,"closed");
        });
        test("changed intermediate page falls back",()->{
            Fixture f=new Fixture();yes(f.train(),"train");Task t=f.begin();Receipt r=f.dispatch(t);
            yes(f.owner.observe(t,r,f.frame(2,6,8))==FALLBACK,"changed");
            yes(f.owner.prepare(t)==null,"closed");
        });
        test("fresh early evidence hands off without more taps",()->{
            Fixture f=new Fixture();yes(f.train(),"train");Task t=f.begin();Receipt r=f.dispatch(t);
            yes(f.owner.observe(t,r,f.evidence(2))==VERIFY,"early");
            yes(f.owner.prepare(t)==null && f.taps==1,"no extras");
        });
        test("whole variant pruning on actual observation",()->{
            Fixture f=new Fixture();yes(f.train(),"train");yes(f.trainPath(1,3,5),"variant");
            Task t=f.begin();Receipt r=f.dispatch(t);
            f.current=f.frame(2,3,8);
            yes(f.owner.observe(t,r,f.current)==CONTINUE,"variant");
            Permit p=f.owner.prepare(t);
            yes(f.owner.dispatch(p,()->f.current,(a,b,c)->b==1&&c==2)!=null,"variant chosen");
        });
        test("route expiration and original task deadline",()->{
            Fixture f=new Fixture();yes(f.train(),"train");Task t=f.begin();
            f.now+=TASK_MS;
            yes(f.owner.prepare(t)==null,"task timeout");
            f.now+=TTL_MS;
            yes(f.owner.available(f.intent,f.current)==0,"expired");
        });
        test("partial witness expiry preserves only live alternatives",()->{
            Fixture f=new Fixture();yes(f.train(),"first");
            f.now+=TTL_MS/2;
            yes(f.trainPath(1,3,5),"second");
            f.begin();
            yes(f.owner.available(f.intent,f.current)==2 && f.owner.linearForBenchmark(f.intent,f.current)==2,"both live");
            f.now=100+TTL_MS;
            yes(f.owner.available(f.intent,f.current)==1 && f.owner.linearForBenchmark(f.intent,f.current)==1,"one live");
            f.now+=TTL_MS;
            yes(f.owner.available(f.intent,f.current)==0 && f.owner.linearForBenchmark(f.intent,f.current)==0,"all expire");
        });
        test("conflicting next action abstains even with matching target",()->{
            Fixture f=new Fixture();yes(f.train(),"first");
            f.generation=new Object(); Frame first=f.frame(1,1,8);
            Training tr=f.owner.beginTraining(f.intent,first);
            Frame second=f.frame(2,5,8);
            yes(f.owner.train(tr,Receipt.acceptedByTrustedAdapter(first,8),second,1),"conflict");
            yes(f.owner.train(tr,Receipt.acceptedByTrustedAdapter(second,5),f.evidence(3),8),"end");
            yes(f.owner.finishTraining(tr,new Proof(tr.token,3,true,new int[]{1,2})),"proof");
            Task t=f.begin();
            yes(t!=null && f.owner.prepare(t)==null && f.taps==0,"ambiguous first action");
        });
        test("frame is immutable despite modified input array",()->{
            Fixture f=new Fixture();int[] source={1,8};
            Frame frame=new Frame(f.scope,f.generation,42,1,source,true,false,true,true);
            source[0]=4;yes(frame.index(1)==1 && frame.index(4)==0,"immutable");
        });
        test("new task invalidates old permit",()->{
            Fixture f=new Fixture();yes(f.train(),"train");Task a=f.begin();Permit old=f.owner.prepare(a);
            Task b=f.begin();yes(b!=null && a!=b,"new task");
            yes(f.owner.dispatch(old,()->f.current,(x,y,z)->true)==null,"stale");
            yes(f.owner.prepare(b)!=null,"new active");
        });
        test("stop serializes competing dispatches",()->{
            Fixture f=new Fixture();yes(f.train(),"train");Task t=f.begin();Permit p=f.owner.prepare(t);
            AtomicInteger calls=new AtomicInteger();
            ExecutorService threads=Executors.newFixedThreadPool(2);
            try {
                Future<?> a=threads.submit(()->f.owner.dispatch(p,()->f.current,(x,y,z)->{calls.incrementAndGet();return true;}));
                Future<?> b=threads.submit(()->f.owner.dispatch(p,()->f.current,(x,y,z)->{calls.incrementAndGet();return true;}));
                a.get(2,TimeUnit.SECONDS);b.get(2,TimeUnit.SECONDS);
                yes(calls.get()==1,"only one accepted");
                f.owner.stop();yes(f.owner.prepare(t)==null,"stopped");
            } catch (Exception ex) { throw new AssertionError(ex); }
            finally { threads.shutdownNow(); }
        });
        test("identical suffix keeps newest independently proved witness",()->{
            Fixture f=new Fixture();yes(f.trainPath(1,4,5),"older full path");
            f.now+=TTL_MS-10;yes(f.trainPath(2,4,5),"newer independent path");
            f.generation=new Object();f.current=f.frame(1,4,8);
            yes(f.owner.available(f.intent,f.current)==1,"one identical suffix");
            Task t=f.owner.begin(f.intent,f.current);yes(t!=null,"task");
            f.now+=15; // older duplicate expires, newer identical suffix is still live
            Permit p=f.owner.prepare(t);yes(p!=null&&p.actionCode()==4,"newer suffix");
            Receipt r=f.owner.dispatch(p,()->f.current,(frame,a,m)->a==1&&m==2);
            yes(r!=null&&f.owner.observe(t,r,f.frame(2,5,8))==CONTINUE,"still proved");
        });
        test("observed variant cannot be resurrected after different variant expires",()->{
            Fixture f=new Fixture();yes(f.trainPath(1,4,5),"older path");
            f.now+=20;yes(f.trainPath(1,6,5),"newer alternative");
            f.now=100+TTL_MS-5;
            Task t=f.begin();Receipt r=f.dispatch(t);
            yes(r!=null,"shared first action");
            f.current=f.frame(++f.tick,4,8);
            yes(f.owner.observe(t,r,f.current)==CONTINUE,"observed older variant");
            f.now+=10; // only the wrong, newer alternative is still live
            yes(f.owner.prepare(t)==null,"cannot resurrect nonobserved alternative");
        });
        test("witness expiry after preparation revokes before physical callback",()->{
            Fixture f=new Fixture();yes(f.train(),"train");f.now=100+TTL_MS-1;
            Task t=f.begin();Permit p=f.owner.prepare(t);yes(p!=null,"prepared");
            f.now+=2;yes(f.owner.dispatch(p,()->f.current,(a,b,c)->{f.taps++;return true;})==null&&f.taps==0,"expired permit");
        });
        System.out.println(tests+" Java tests passed");
    }
}
