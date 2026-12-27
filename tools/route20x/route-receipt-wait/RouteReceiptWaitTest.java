package nl.lokaal.aiknop;

final class RouteReceiptWaitTest {
    private static int checks;
    private static final RouteKernel.Scope S=new RouteKernel.Scope(11,21,31);
    private static final RouteKernel.Intent GOAL=new RouteKernel.Intent(S,4);
    private static final class Clock implements RouteKernel.Clock {long now=100;public long now(){return now;}}
    private static void check(boolean yes,String name){checks++;if(!yes)throw new AssertionError(name);}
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
    public static void main(String[] args){
        for(long at:new long[]{0,1,100,100000,Long.MAX_VALUE-300}){
            for(int offset=-5;offset<=250;offset++){
                long now=at+offset;
                boolean within=offset>=0&&offset<=240;
                check(RouteReceiptWait.within(at,now)==within,"monotonic deadline");
                long expected=offset>=0&&offset<=220?Math.min(100,240-offset):0;
                check(RouteReceiptWait.next(at,now,false)==expected,"one bounded delay");
                check(RouteReceiptWait.next(at,now,true)==0,"already used");
            }
        }
        check(RouteReceiptWait.next(-1,Long.MAX_VALUE,false)==0,"none");
        check(RouteReceiptWait.next(Long.MAX_VALUE,Long.MIN_VALUE,false)==0,"clock regression");
        check(RouteReceiptWait.next(Long.MAX_VALUE,Long.MAX_VALUE,false)==100,"max timestamp");
        for(int repeat=0;repeat<32;repeat++){
            Clock clock=new Clock();RouteKernel.Owner owner=new RouteKernel.Owner(clock);
            train(owner);
            Object gen=new Object();
            RouteKernel.Frame first=frame(S,gen,7,1,1,8);
            RouteKernel.Task task=owner.begin(GOAL,first);
            check(task!=null,"task");
            check(!owner.awaitingSource(task,null,first),"no receipt");
            RouteKernel.Permit permit=owner.prepare(task);
            check(permit!=null,"permit");
            int[] effects={0};
            RouteKernel.Receipt accepted=owner.dispatch(permit,()->first,(f,a,m)->{effects[0]++;return true;});
            check(accepted!=null&&effects[0]==1,"actual action");
            check(owner.awaitingSource(task,accepted,frame(S,gen,7,1,1,8)),"fresh unchanged source");
            check(!owner.awaitingSource(task,RouteKernel.Receipt.acceptedByTrustedAdapter(first,1),first),"forged receipt");
            check(!owner.awaitingSource(task,accepted,frame(S,new Object(),7,1,1,8)),"generation");
            check(!owner.awaitingSource(task,accepted,frame(S,gen,8,1,1,8)),"window");
            check(!owner.awaitingSource(task,accepted,frame(S,gen,7,2,1,8)),"tick");
            check(!owner.awaitingSource(task,accepted,frame(S,gen,7,1,4,8)),"changed controls");
            check(!owner.awaitingSource(task,accepted,frame(new RouteKernel.Scope(11,22,31),gen,7,1,1,8)),"scope");
            check(!owner.awaitingSource(task,accepted,new RouteKernel.Frame(S,gen,7,1,new int[]{1,8},true,false,false,true)),"permission");
            check(!owner.awaitingSource(task,accepted,null),"missing screen");
            check(owner.awaitingSource(task,accepted,first)&&effects[0]==1,"non-consuming check");
            RouteKernel.Frame next=frame(S,gen,7,2,4,8);
            check(owner.observe(task,accepted,next)==RouteKernel.CONTINUE,"fresh transition");
            check(!owner.awaitingSource(task,accepted,first),"consumed receipt");
            RouteKernel.Permit last=owner.prepare(task);
            check(last!=null,"next permit");
            RouteKernel.Receipt terminal=owner.dispatch(last,()->next,(f,a,m)->{effects[0]++;return true;});
            check(terminal!=null&&effects[0]==2,"second actual action");
            check(owner.awaitingSource(task,terminal,next),"terminal source still unchanged");
            if(repeat%4==0){owner.stop();check(!owner.awaitingSource(task,terminal,next),"STOP");}
            else if(repeat%4==1){owner.invalidate(false);check(!owner.awaitingSource(task,terminal,next),"revision");}
            else if(repeat%4==2){clock.now+=RouteKernel.TTL_MS;check(!owner.awaitingSource(task,terminal,next),"expired");}
            else {RouteKernel.Frame done=new RouteKernel.Frame(S,gen,7,3,new int[0],true,true,true,true);
                check(owner.observe(task,terminal,done)==RouteKernel.VERIFY,"independent verifier remains mandatory");}
            check(effects[0]==2,"no repeated dispatch");
        }
        System.out.println("{\"receipt_wait_controls\":"+checks+",\"physical_device_runs\":0}");
    }
}
