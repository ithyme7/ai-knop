package route20x;

import java.util.Arrays;

/** Actual kernel cross-intent proof controls. No Android, models or timing. */
final class RouteTransferTest {
    private static int checks;
    private static void check(boolean ok,String name){checks++;if(!ok)throw new AssertionError(name);}
    private static final RouteKernel.Scope S=new RouteKernel.Scope(11,21,31);
    private static final class Clock implements RouteKernel.Clock {long now=100;public long now(){return now;}}
    private static RouteKernel.Frame frame(RouteKernel.Scope scope,Object gen,int tick,int... codes){
        return new RouteKernel.Frame(scope,gen,7,tick,codes,true,false,true,true);
    }
    private static RouteKernel.Frame evidence(RouteKernel.Scope scope,Object gen,int tick){
        return new RouteKernel.Frame(scope,gen,7,tick,new int[0],true,true,true,true);
    }
    private static RouteKernel.Intent goal(RouteKernel.Scope scope,int target){return new RouteKernel.Intent(scope,target);}
    private static void learn(RouteKernel.Owner owner,RouteKernel.Scope scope,int original,int[][] shapes,int[] actions,int[] markers,boolean verify){
        Object gen=new Object();
        RouteKernel.Frame a=frame(scope,gen,1,shapes[0]);
        RouteKernel.Training training=owner.beginTraining(goal(scope,original),a);
        check(training!=null,"training start");
        int[] ticks=new int[actions.length];
        for(int i=0;i<actions.length;i++){
            RouteKernel.Frame b=i+1<shapes.length?frame(scope,gen,i+2,shapes[i+1]):evidence(scope,gen,i+2);
            RouteKernel.Receipt receipt=RouteKernel.Receipt.acceptedByTrustedAdapter(a,actions[i]);
            check(receipt!=null&&owner.train(training,receipt,b,markers[i]),"accepted training receipt");
            ticks[i]=i+1;a=b;
        }
        check(owner.finishTraining(training,new RouteKernel.Proof(training.token,a.tick,verify,ticks))==verify,
            "only independent proof publishes");
    }
    private static RouteKernel.Receipt act(RouteKernel.Owner owner,RouteKernel.Task task,RouteKernel.Frame scan,int action,int marker){
        RouteKernel.Permit p=owner.prepare(task);
        check(p!=null&&p.actionCode()==action&&p.markerCode()==marker,"expected fresh action and marker");
        RouteKernel.Receipt receipt=owner.dispatch(p,()->scan,(f,a,m)->a==scan.index(action)&&m==scan.index(marker));
        check(receipt!=null,"accepted exact action");return receipt;
    }
    public static void main(String[] args){
        Clock c=new Clock();RouteKernel.Owner owner=new RouteKernel.Owner(c);
        int[][] shapes={{1,8},{4,5,8}};
        learn(owner,S,4,shapes,new int[]{1,4},new int[]{8,8},true);
        Object gen=new Object();
        RouteKernel.Frame first=frame(S,gen,1,1,8),next=frame(S,gen,2,8,5,4);
        RouteKernel.Intent target=goal(S,5);
        check(owner.begin(target,first)==null,"default off, no invented exact witness");
        RouteKernel.Task t=owner.begin(target,first,true);
        check(t!=null&&t.transferred,"verified prior prefix found");
        RouteKernel.Receipt a=act(owner,t,frame(S,gen,1,8,1),1,8);
        check(owner.observe(t,a,next)==RouteKernel.CONTINUE,"fresh intermediate verified");
        RouteKernel.Receipt b=act(owner,t,next,5,8);
        check(owner.observe(t,b,evidence(S,gen,3))==RouteKernel.VERIFY,"new goal independently verifiable");
        check(owner.available(target,first)==0&&owner.begin(target,first)==null,"transfer never published as exact memory");
        // New target already visible: ordinary exact reflex, not a transfer.
        check(owner.begin(target,next,true)==null,"visible exact target needs no detour");
        check(owner.begin(goal(new RouteKernel.Scope(11,22,31),5),frame(new RouteKernel.Scope(11,22,31),gen,1,1,8),true)==null,"profile mismatch");
        check(owner.begin(goal(new RouteKernel.Scope(11,21,32),5),frame(new RouteKernel.Scope(11,21,32),gen,1,1,8),true)==null,"install mismatch");
        check(owner.begin(goal(S,6),first,true)==null,"unseen destination");
        check(owner.begin(target,frame(S,gen,1,1,9),true)==null,"changed source landmark");
        t=owner.begin(target,first,true);a=act(owner,t,first,1,8);
        check(owner.observe(t,a,frame(S,gen,2,4,5,9))==RouteKernel.FALLBACK,"changed intermediate shape");
        check(owner.prepare(t)==null,"no action after mismatch");
        t=owner.begin(target,first,true);a=act(owner,t,first,1,8);
        check(owner.observe(t,a,evidence(S,gen,2))==RouteKernel.FALLBACK,"intermediate cannot certify terminal");
        t=owner.begin(target,first,true);RouteKernel.Permit p=owner.prepare(t);owner.stop();
        check(owner.dispatch(p,()->first,(f,x,y)->{throw new AssertionError("post-STOP action");})==null,"STOP");
        t=owner.begin(target,first,true);p=owner.prepare(t);c.now+=RouteKernel.TTL_MS;
        check(owner.dispatch(p,()->first,(f,x,y)->{throw new AssertionError("expired action");})==null,"expiry in flight");
        check(owner.begin(target,first,true)==null,"expired prefix");
        c.now=100;owner=new RouteKernel.Owner(c);
        learn(owner,S,4,shapes,new int[]{1,4},new int[]{8,8},false);
        check(owner.begin(target,first,true)==null,"failed training unavailable");
        // If the requested destination was the old landmark, no alternate
        // marker may be fabricated, even though a different button exists.
        learn(owner,S,4,new int[][]{{1,9},{4,8,9}},new int[]{1,4},new int[]{9,8},true);
        check(owner.begin(goal(S,8),frame(S,gen,1,1,9),true)==null,"old marker is requested target");
        // Two different verified prefixes to the same inferred target are
        // ambiguous and may not be ranked or tried by this experiment.
        owner=new RouteKernel.Owner(c);
        learn(owner,S,4,new int[][]{{1,2,8},{4,5,8}},new int[]{1,4},new int[]{8,8},true);
        learn(owner,S,6,new int[][]{{1,2,8},{5,6,8}},new int[]{2,6},new int[]{8,8},true);
        RouteKernel.Frame ambiguous=frame(S,gen,1,1,2,8);
        check(owner.begin(target,ambiguous,true)==null,"ambiguous transfer paths");
        // A genuine exact witness must win rather than novel transfer.
        learn(owner,S,5,new int[][]{{1,2,8},{5,9}},new int[]{2,5},new int[]{8,9},true);
        t=owner.begin(target,ambiguous,true);
        check(t!=null&&!t.transferred,"exact priority");
        act(owner,t,ambiguous,2,8);
        owner.invalidate(false);check(owner.begin(target,ambiguous,true)==null,"erase and disable");
        // Four-step bound, no speculative long route expansion.
        owner=new RouteKernel.Owner(c);
        learn(owner,S,4,new int[][]{{1,8},{2,8},{3,8},{6,8},{4,5,8}},
            new int[]{1,2,3,6,4},new int[]{8,8,8,8,8},true);
        check(owner.begin(target,first,true)==null,"bounded transfer");
        for(int i=0;i<200;i++){
            Clock clock=new Clock();RouteKernel.Owner k=new RouteKernel.Owner(clock);
            learn(k,S,4,shapes,new int[]{1,4},new int[]{8,8},true);
            Object generation=new Object();
            RouteKernel.Frame x=frame(S,generation,1,8,1);
            RouteKernel.Task task=k.begin(target,x,true);
            check(task!=null&&task.transferred,"deterministic transfer");
            RouteKernel.Receipt receipt=act(k,task,x,1,8);
            RouteKernel.Frame y=frame(S,generation,2,5,8,4);
            check(k.observe(task,receipt,y)==RouteKernel.CONTINUE,"reordered fresh target");
            receipt=act(k,task,y,5,8);
            check(k.observe(task,receipt,evidence(S,generation,3))==RouteKernel.VERIFY,"terminal independent proof needed");
            check(k.available(target,x)==0,"no speculative memory publication");
        }
        System.out.println("{\"cross_intent_transfer_controls\":"+checks+"}");
    }
}
