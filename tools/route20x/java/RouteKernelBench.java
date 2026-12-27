package route20x;

import static route20x.RouteKernel.*;
import java.util.Arrays;

/** Actual local JVM lookup benchmark. No UI, model, or end-to-end timing. */
public final class RouteKernelBench {
    static volatile long sink;
    static final class Prepared {
        final long[] now={100L};
        final Owner owner=new Owner(()->now[0]);
        final Intent[] intents;
        final Frame[] frames;
        Prepared(int size) {
            intents=new Intent[size];frames=new Frame[size];
            for (int i=0;i<size;i++) {
                Scope scope=new Scope(i+1,1,1);Intent intent=new Intent(scope,5);
                Object generation=new Object();
                Frame first=new Frame(scope,generation,42,1,new int[]{1,8},true,false,true,true);
                Frame second=new Frame(scope,generation,42,2,new int[]{5,8},true,false,true,true);
                Frame evidence=new Frame(scope,generation,42,3,new int[0],true,true,true,true);
                Training t=owner.beginTraining(intent,first);
                if (t==null || !owner.train(t,Receipt.acceptedByTrustedAdapter(first,1),second,8)
                    || !owner.train(t,Receipt.acceptedByTrustedAdapter(second,5),evidence,8)
                    || !owner.finishTraining(t,new Proof(t.token,3,true,new int[]{1,2})))
                    throw new AssertionError("training");
                if (owner.available(intent,first)!=1) throw new AssertionError("lookup");
                intents[i]=intent;frames[i]=first;
            }
        }
        double run(boolean indexed,int count) {
            long sum=0;long start=System.nanoTime();
            for (int i=0;i<count;i++) {
                int n=(i*17)&(intents.length-1);
                sum+=indexed?owner.available(intents[n],frames[n]):owner.linearForBenchmark(intents[n],frames[n]);
            }
            long duration=System.nanoTime()-start;
            if (sum!=count) throw new AssertionError("mismatch");
            sink=sum;
            return (double)duration/count;
        }
    }
    static double median(double[] ns) { Arrays.sort(ns);return ns[ns.length/2]; }
    public static void main(String[] args) {
        for (int size:new int[]{1,16,64}) {
            Prepared p=new Prepared(size);
            for (int i=0;i<4;i++){p.run(true,200000);p.run(false,200000);}
            double[] linear=new double[7],index=new double[7];
            for (int i=0;i<7;i++) {
                if ((i&1)==0) {linear[i]=p.run(false,200000);index[i]=p.run(true,200000);}
                else {index[i]=p.run(true,200000);linear[i]=p.run(false,200000);}
            }
            double a=median(linear),b=median(index);
            System.out.printf(java.util.Locale.ROOT,"%d witnesses: linear %.1f ns, indexed %.1f ns, %.2fx ratio%n",size,a,b,a/b);
        }
        System.out.println("JVM local lookup only; not model or Android elapsed time.");
    }
}
