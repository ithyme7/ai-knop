package route20x;

import static route20x.RouteKernel.*;

/** Matched complete in-memory replay benchmark. Synthetic frames/actuators;
 * no Android scanning, model calls, UI scheduling, or physical timing. */
public final class RouteReplayBench {
    static volatile long sink;
    private static final Actuator ACCEPT=(frame,action,marker)->
        action==2&&marker==1&&frame.index(8)==1;

    private static final class Sample {
        final Intent intent;
        final Frame[] observed=new Frame[4],fresh=new Frame[3];
        final int[] actions;
        Sample(Intent intent,int middle) {
            this.intent=intent;Object generation=new Object();
            actions=new int[]{1,middle,5};
            observed[0]=new Frame(intent.scope,generation,42,1,new int[]{1,8},true,false,true,true);
            observed[1]=new Frame(intent.scope,generation,42,2,new int[]{middle,8},true,false,true,true);
            observed[2]=new Frame(intent.scope,generation,42,3,new int[]{5,8},true,false,true,true);
            observed[3]=new Frame(intent.scope,generation,42,4,new int[0],true,true,true,true);
            for(int i=0;i<3;i++)
                fresh[i]=new Frame(intent.scope,generation,42,i+1,new int[]{8,actions[i]},true,false,true,true);
        }
    }

    public static final class Prepared {
        private final Owner owner=new Owner(()->100L);
        private final Sample[] samples=new Sample[1024];
        public Prepared(int witnesses) {
            int variants=witnesses==1?1:4;
            if(witnesses!=1&&witnesses%variants!=0)throw new IllegalArgumentException("witness count");
            int scopes=witnesses/variants;Intent[] intents=new Intent[scopes];
            int[] middle={2,4,6,7};
            for(int i=0;i<scopes;i++) {
                Intent intent=new Intent(new Scope(i+1,1,1),5);intents[i]=intent;
                for(int v=0;v<variants;v++) {
                    Sample s=new Sample(intent,middle[v]);
                    Training tr=owner.beginTraining(intent,s.observed[0]);
                    if(tr==null)throw new AssertionError("train begin");
                    for(int step=0;step<3;step++)
                        if(!owner.train(tr,Receipt.acceptedByTrustedAdapter(s.observed[step],s.actions[step]),
                            s.observed[step+1],8))throw new AssertionError("train step");
                    if(!owner.finishTraining(tr,new Proof(tr.token,4,true,new int[]{1,2,3})))
                        throw new AssertionError("train proof");
                }
            }
            // Unique synthetic generations prepared outside the timed interval;
            // both arms use the same sequence and reorder at every dispatch.
            for(int i=0;i<samples.length;i++)
                samples[i]=new Sample(intents[(i*17)%scopes],middle[(i/scopes)%variants]);
        }
        public double run(int count) {
            long sum=0,start=System.nanoTime();
            for(int i=0;i<count;i++){
                Sample s=samples[i&(samples.length-1)];
                Task task=owner.begin(s.intent,s.observed[0]);
                if(task==null)throw new AssertionError("begin");
                for(int step=0;step<3;step++){
                    Permit permit=owner.prepare(task);
                    if(permit==null||permit.actionCode()!=s.actions[step]||permit.markerCode()!=8)
                        throw new AssertionError("prepare");
                    final Frame ready=s.fresh[step];
                    Receipt receipt=owner.dispatch(permit,()->ready,ACCEPT);
                    if(receipt==null||receipt.action!=s.actions[step]||receipt.source!=ready)
                        throw new AssertionError("dispatch");
                    int result=owner.observe(task,receipt,s.observed[step+1]);
                    if(result!=(step==2?VERIFY:CONTINUE))throw new AssertionError("observe");
                    sum+=receipt.action;
                }
            }
            long elapsed=System.nanoTime()-start;
            if(sum<=0)throw new AssertionError("empty");
            sink=sum;return (double)elapsed/count;
        }
    }
}
