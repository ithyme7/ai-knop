package route20x;

/** Heading-bound route identities. Only synthetic trusted adapter codes,
 * no Android nodes, performance inference, real model or device. */
final class RouteHeadingTest {
    private static int checks;
    private static void check(boolean ok,String label){checks++;if(!ok)throw new AssertionError(label);}
    private static final RouteKernel.Scope S=new RouteKernel.Scope(11,21,31);
    private static final RouteKernel.Intent GOAL=new RouteKernel.Intent(S,5);
    private static final int[] FIRST={1,2,8}, A={4,5,8}, B={5,7,8};
    private static final class Clock implements RouteKernel.Clock {long now=100;public long now(){return now;}}
    private static RouteKernel.Frame frame(RouteKernel.Scope scope,Object gen,int tick,int heading,boolean bound,int... buttons){
        return new RouteKernel.Frame(scope,gen,7,tick,buttons,true,false,true,true,heading,bound);
    }
    private static RouteKernel.Frame evidence(RouteKernel.Scope scope,Object gen,int tick){
        return new RouteKernel.Frame(scope,gen,7,tick,new int[0],true,true,true,true);
    }
    private static void learn(RouteKernel.Owner owner,RouteKernel.Scope scope,int head1,int head2,boolean bound,int action,int[] next,boolean verify){
        Object gen=new Object();
        RouteKernel.Intent intent=new RouteKernel.Intent(scope,5);
        RouteKernel.Frame first=frame(scope,gen,1,head1,bound,FIRST),second=frame(scope,gen,2,head2,bound,next);
        RouteKernel.Training training=owner.beginTraining(intent,first);
        check(training!=null,"training start");
        check(owner.train(training,RouteKernel.Receipt.acceptedByTrustedAdapter(first,action),second,8),"first receipt");
        RouteKernel.Frame last=evidence(scope,gen,3);
        check(owner.train(training,RouteKernel.Receipt.acceptedByTrustedAdapter(second,5),last,8),"terminal receipt");
        check(owner.finishTraining(training,new RouteKernel.Proof(training.token,3,verify,new int[]{1,2}))==verify,"independent training proof");
    }
    private static RouteKernel.Receipt act(RouteKernel.Owner owner,RouteKernel.Task task,RouteKernel.Frame scan,int action){
        RouteKernel.Permit permit=owner.prepare(task);
        check(permit!=null&&permit.actionCode()==action&&permit.markerCode()==8,"right action and distinct marker");
        RouteKernel.Receipt receipt=owner.dispatch(permit,()->scan,(f,a,m)->a==scan.index(action)&&m==scan.index(8));
        check(receipt!=null,"checked actual action");return receipt;
    }
    private static void replay(RouteKernel.Owner owner,int h1,int h2,int action,int[] next){
        Object gen=new Object();
        RouteKernel.Frame first=frame(S,gen,1,h1,true,2,8,1);
        RouteKernel.Task task=owner.begin(GOAL,first);
        check(task!=null&&!task.transferred,"exact heading-bound replay");
        RouteKernel.Receipt receipt=act(owner,task,frame(S,gen,1,h1,true,8,1,2),action);
        RouteKernel.Frame second=frame(S,gen,2,h2,true,next);
        check(owner.observe(task,receipt,second)==RouteKernel.CONTINUE,"fresh heading-bound destination");
        receipt=act(owner,task,second,5);
        check(owner.observe(task,receipt,evidence(S,gen,3))==RouteKernel.VERIFY,"terminal still separately verified");
    }
    public static void main(String[] args){
        Clock c=new Clock();RouteKernel.Owner owner=new RouteKernel.Owner(c);
        // Same control mask, same task, distinct confirmed headings. The
        // old shape-only lane must reject these conflicting routes.
        learn(owner,S,0,0,false,1,A,true);learn(owner,S,0,0,false,2,B,true);
        Object gen=new Object();RouteKernel.Frame legacy=frame(S,gen,1,0,false,FIRST);
        RouteKernel.Task task=owner.begin(GOAL,legacy);
        check(task!=null&&owner.prepare(task)==null,"legacy ambiguous shape remains fallback");
        check(owner.begin(GOAL,frame(S,gen,1,3,true,FIRST))==null,"no legacy to bound promotion");
        learn(owner,S,3,9,true,1,A,true);learn(owner,S,6,10,true,2,B,true);
        replay(owner,3,9,1,A);replay(owner,6,10,2,B);
        check(owner.available(GOAL,legacy)==2,"legacy bucket unchanged");
        for(int h=0;h<=18;h++){
            RouteKernel.Frame f=frame(S,gen,1,h,true,FIRST);
            boolean valid=h>=1&&h<=16&&h!=1&&h!=2&&h!=8;
            check((f.shape!=0)==valid,"invalid/overlapping title cannot supply frame");
            check(owner.available(GOAL,f)==(h==3||h==6?1:0),"closed exact heading bucket");
            check(owner.available(GOAL,f)==owner.linearForBenchmark(GOAL,f),"index vs linear discriminator");
        }
        check(owner.begin(GOAL,frame(S,gen,1,0,true,FIRST))==null,"missing proof cannot use legacy path");
        check(owner.begin(GOAL,frame(S,gen,1,11,true,FIRST))==null,"unknown heading");
        RouteKernel.Frame first=frame(S,gen,1,3,true,FIRST);
        task=owner.begin(GOAL,first);RouteKernel.Permit permit=owner.prepare(task);
        check(permit!=null,"permit before heading change");
        check(owner.dispatch(permit,()->frame(S,gen,1,6,true,FIRST),(f,a,m)->{throw new AssertionError("wrong title action");})==null,
            "changed heading before final dispatch");
        task=owner.begin(GOAL,first);RouteKernel.Receipt rc=act(owner,task,first,1);
        check(owner.observe(task,rc,frame(S,gen,2,10,true,A))==RouteKernel.FALLBACK,"same mask but wrong next heading");
        check(owner.prepare(task)==null,"no second action after changed title");
        task=owner.begin(GOAL,first);rc=act(owner,task,first,1);
        check(owner.observe(task,rc,frame(S,gen,2,0,false,A))==RouteKernel.FALLBACK,"cannot silently leave heading mode");
        task=owner.begin(GOAL,first);permit=owner.prepare(task);owner.stop();
        check(owner.dispatch(permit,()->first,(f,a,m)->{throw new AssertionError("post STOP dispatch");})==null,"STOP");
        task=owner.begin(GOAL,first);permit=owner.prepare(task);c.now+=RouteKernel.TTL_MS;
        check(owner.dispatch(permit,()->first,(f,a,m)->{throw new AssertionError("expired dispatch");})==null,"expiry");
        check(owner.begin(GOAL,first)==null,"expired heading routes");
        c.now=100;owner=new RouteKernel.Owner(c);
        learn(owner,S,3,9,true,1,A,true);learn(owner,S,6,10,true,2,B,true);
        // Existing cross-intent transfer cannot cross heading partitions.
        RouteKernel.Intent novel=new RouteKernel.Intent(S,4);
        task=owner.begin(novel,first,true);
        check(task!=null&&task.transferred,"bound prior prefix");
        rc=act(owner,task,first,1);
        RouteKernel.Frame second=frame(S,gen,2,9,true,A);
        check(owner.observe(task,rc,second)==RouteKernel.CONTINUE,"bound transfer next");
        rc=act(owner,task,second,4);
        check(owner.observe(task,rc,evidence(S,gen,3))==RouteKernel.VERIFY,"bound transfer terminal");
        check(owner.available(novel,first)==0,"transfer still not published");
        check(owner.begin(novel,frame(S,gen,1,6,true,FIRST),true)==null,"different heading has no target prefix");
        RouteKernel.Scope other=new RouteKernel.Scope(11,22,31);
        check(owner.begin(new RouteKernel.Intent(other,5),frame(other,gen,1,3,true,FIRST),true)==null,"profile mismatch");
        // Even a same heading is not enough if two verified actions conflict.
        learn(owner,S,3,10,true,2,B,true);task=owner.begin(GOAL,first);
        check(task!=null&&owner.prepare(task)==null,"same heading conflict remains ambiguous");
        RouteKernel.Owner missing=new RouteKernel.Owner(c);
        RouteKernel.Training session=missing.beginTraining(GOAL,first);
        check(session!=null&&!missing.train(session,RouteKernel.Receipt.acceptedByTrustedAdapter(first,1),
            frame(S,gen,2,0,false,A),8),"training cannot mix heading-bound and unbound frames");
        check(missing.available(GOAL,first)==0,"failed training cannot publish");
        // Stress both route variants with reordered current controls,
        // varying closed headings and deterministic fresh generation.
        int[] hs={3,6,9,10,11,12,13,14,15,16};
        for(int i=0;i<200;i++){
            int h1=hs[i%hs.length],h2=hs[(i+1)%hs.length];
            RouteKernel.Owner fresh=new RouteKernel.Owner(new Clock());
            learn(fresh,S,h1,9,true,1,A,true);learn(fresh,S,h2,10,true,2,B,true);
            replay(fresh,h1,9,1,A);replay(fresh,h2,10,2,B);
            RouteKernel.Frame f=frame(S,new Object(),1,h1,true,FIRST);
            check(fresh.available(GOAL,f)==1&&fresh.linearForBenchmark(GOAL,f)==1,"deterministic heading index");
        }
        System.out.println("{\"heading_bound_route_controls\":"+checks+"}");
    }
}
