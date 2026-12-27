package nl.lokaal.aiknop;

/** Exercise real kernel decisions, real Live.Run history, and the one-shot adapter. */
final class RouteCommitTest {
    private static int checks;
    private static final RouteKernel.Scope S=new RouteKernel.Scope(11,21,31);
    private static final RouteKernel.Intent GOAL=new RouteKernel.Intent(S,4);
    private static final String GOAL_TEXT="Open Routeproef Atlas, daarna navigeer naar Collecties.";
    private static final Live.Choice MENU=new Live.Choice("nav","Menu","fixture/menu");
    private static void check(boolean yes,String name){checks++;if(!yes)throw new AssertionError(name);}
    private static final class Clock implements RouteKernel.Clock {long now=100;public long now(){return now;}}
    private static RouteKernel.Frame frame(RouteKernel.Scope scope,Object gen,int window,int tick,int... codes){
        return new RouteKernel.Frame(scope,gen,window,tick,codes,true,false,true,true);
    }
    private static void train(RouteKernel.Owner owner){
        Object gen=new Object();
        RouteKernel.Frame a=frame(S,gen,7,1,1,8),b=frame(S,gen,7,2,4,8);
        RouteKernel.Training training=owner.beginTraining(GOAL,a);
        check(training!=null,"training");
        check(owner.train(training,RouteKernel.Receipt.acceptedByTrustedAdapter(a,1),b,8),"first receipt");
        RouteKernel.Frame done=new RouteKernel.Frame(S,gen,7,3,new int[0],true,true,true,true);
        check(owner.train(training,RouteKernel.Receipt.acceptedByTrustedAdapter(b,4),done,8),"second receipt");
        check(owner.finishTraining(training,new RouteKernel.Proof(training.token,3,true,new int[]{1,2})),"independent terminal proof");
    }
    private static Live.Run run(){return new Live.Run(GOAL_TEXT,false,false,1000,true);}
    private static boolean reserve(Live.Run run){return run.reserve(run.tag(),1001,"actual-scene",MENU,false);}
    public static void main(String[] args){
        for(int repeat=0;repeat<32;repeat++)for(int scenario=0;scenario<8;scenario++){
            Clock clock=new Clock();RouteKernel.Owner owner=new RouteKernel.Owner(clock);
            train(owner);
            Object gen=new Object();RouteKernel.Frame initial=frame(S,gen,7,1,1,8);
            RouteKernel.Task task=owner.begin(GOAL,initial);
            check(task!=null,"learned route");
            RouteKernel.Permit permit=owner.prepare(task);
            check(permit!=null,"permit");
            RouteKernel.Frame finalFrame=initial;
            if(scenario==1)finalFrame=frame(S,gen,7,1,1,9);
            if(scenario==2)finalFrame=frame(S,new Object(),7,1,1,8);
            if(scenario==3)finalFrame=frame(new RouteKernel.Scope(11,22,31),gen,7,1,1,8);
            if(scenario==4)finalFrame=frame(S,gen,8,1,1,8);
            if(scenario==5)finalFrame=frame(S,gen,7,2,1,8);
            if(scenario==6)owner.stop();
            if(scenario==7)clock.now+=RouteKernel.TTL_MS;
            Live.Run r=run();RouteDispatchGate gate=new RouteDispatchGate();int[] effects={0},reservations={0};
            final RouteKernel.Frame fresh=finalFrame;
            RouteKernel.Receipt receipt=owner.dispatch(permit,()->fresh,(f,a,m)->gate.commit(
                ()->{reservations[0]++;return reserve(r);},
                ()->{effects[0]++;return true;}));
            if(scenario==0){
                check(receipt!=null&&reservations[0]==1&&effects[0]==1&&r.count()==1,"actually checked attempt");
                check(!reserve(r),"real action still protected by original repeat guard");
            }else{
                check(receipt==null&&!gate.refused()&&!gate.uncertain(),"rejected permit never enters reservation");
                check(effects[0]==0&&reservations[0]==0&&r.count()==0,"no phantom history or physical effect");
                check(reserve(r)&&r.count()==1,"same independent ordinary action remains available");
            }
        }
        for(int i=0;i<64;i++){
            Live.Run r=run();RouteDispatchGate gate=new RouteDispatchGate();
            check(reserve(r),"initial ordinary reservation");
            check(!gate.commit(()->reserve(r),()->{throw new AssertionError("duplicate physical operation");}),"duplicate reserve rejected");
            check(gate.refused()&&!gate.uncertain()&&r.count()==1,"ordinary repetition remains checked");
            check(!gate.commit(()->{throw new AssertionError("second reservation");},()->true),"one-shot gate");
            RouteDispatchGate uncertain=new RouteDispatchGate();Live.Run fresh=run();
            check(!uncertain.commit(()->reserve(fresh),()->false),"false effect");
            check(uncertain.uncertain()&&!uncertain.refused()&&fresh.count()==1,"false effect never automatic fallback");
            check(!uncertain.commit(()->true,()->{throw new AssertionError("second effect");}),"false cannot retry");
            RouteDispatchGate thrown=new RouteDispatchGate();boolean caught=false;
            try{thrown.commit(()->{throw new IllegalStateException("unknown reservation state");},()->true);}catch(IllegalStateException expected){caught=true;}
            check(caught&&thrown.uncertain()&&!thrown.refused(),"throwing reservation fails closed");
            RouteDispatchGate effectThrown=new RouteDispatchGate();caught=false;
            try{effectThrown.commit(()->true,()->{throw new IllegalStateException("unknown effect");});}catch(IllegalStateException expected){caught=true;}
            check(caught&&effectThrown.uncertain()&&!effectThrown.refused(),"throwing effect fails closed");
        }
        System.out.println("{\"route_commit_controls\":"+checks+",\"physical_device_runs\":0}");
    }
}
