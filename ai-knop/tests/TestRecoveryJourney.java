package nl.lokaal.aiknop;

/** Policy-level synthetic journeys. No actual model or Android node exists.
 * Baseline reproduces the 10.9 behavior for noncompiled pending choices:
 * discard on partial and request another decision after a complete scan. */
public final class TestRecoveryJourney {
    static final class Result {int calls,dispatches;boolean success;}
    static void require(boolean value){if(!value)throw new AssertionError();}
    static Result journey(int seed,boolean optimized){
        int family=seed%10;
        int failures=family==0?0:family==1||family==4?2:family==2?3:1;
        boolean exact=family!=4&&family!=5,scope=family!=6,stop=family==7,proof=family!=8;
        int cause=family==5?RunSignals.PART_SIZE:family==9?RunSignals.PART_CHANGED:RunSignals.PART_NULL;
        Live.Run r=new Live.Run("Open Menu",false,false,0,true);
        Live.Choice action=new Live.Choice("nav","Menu","menu");
        Result out=new Result();int tag=r.tag();long now=10;
        require(r.begin(tag,now));out.calls++;require(r.receive(tag,r.id,r.tick,now+1));
        boolean retained=true;
        for(int i=0;i<failures;i++){
            now+=PartialRecovery.delay(i);
            if(stop){r.stop();require(!r.reserve(tag,now,"partial",action));return out;}
            if(!scope||i>=PartialRecovery.limit(cause))return out;
            if(!optimized||!PartialRecovery.retain(cause,i,scope,exact))retained=false;
            require(out.dispatches==0); // partial scans cannot act or prove success
        }
        if(!retained){require(r.begin(tag,now));out.calls++;require(r.receive(tag,r.id,r.tick,now+1));}
        require(r.reserve(tag,now+2,"complete",action));out.dispatches++;
        require(!r.reserve(tag,now+3,"complete",action));
        out.success=proof; // separate complete post-dispatch verification
        return out;
    }
    public static void main(String[] args){
        int n=1200,baselineCalls=0,optimizedCalls=0,success=0,normal=0,normalSuccess=0,errors=0;
        for(int i=0;i<n;i++){
            Result old=journey(i,false),fast=journey(i,true);
            if(old.success!=fast.success||old.dispatches!=fast.dispatches||fast.dispatches>1||fast.calls>old.calls)errors++;
            baselineCalls+=old.calls;optimizedCalls+=fast.calls;if(fast.success)success++;
            if(i%10==1||i%10==2||i%10==9){normal++;if(fast.success)normalSuccess++;}
        }
        require(errors==0);
        System.out.printf("synthetic journeys=%d baseline_calls=%d optimized_calls=%d success=%d normal_recovery=%d/%d errors=%d%n",n,baselineCalls,optimizedCalls,success,normalSuccess,normal,errors);
    }
}
