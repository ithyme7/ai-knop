package nl.lokaal.aiknop;

import java.util.*;

/** Deterministic schedule simulation, not elapsed Android time. */
public final class TestRecoveryWake {
    static void require(boolean valid){if(!valid)throw new AssertionError();}
    static long percentile(long[] values,double p){long[] copy=values.clone();Arrays.sort(copy);return copy[(int)Math.ceil(p*copy.length)-1];}
    public static void main(String[] args){
        Random random=new Random(9485);int trials=1800;
        long[] old=new long[trials],fresh=new long[trials];int wakes=0,retained=0,eligible=0;
        for(int i=0;i<trials;i++){
            int n=i%6,delay=PartialRecovery.delay(n),window=5+i%13;
            long now=1000+i*5000L,elapsed=random.nextInt(delay+100);
            int kind=i%9;
            ObservationWake wake=new ObservationWake();wake.arm(window,"example.app",now,delay,32);
            int otherWindow=kind==1?window+1:window;
            String otherPkg=kind==2?"other.app":kind==3?null:"example.app";
            long timestamp=kind==4?now-1:kind==5?now+elapsed+1:now+elapsed;
            if(kind==6)wake.clear(); // STOP, pause or cancelled timer
            int result=wake.event(otherWindow,otherPkg,timestamp,now+elapsed);
            boolean expected=(kind==0||kind>=7)&&elapsed+32<delay;
            require((result>=0)==expected);
            if(expected){require(result==32);wakes++;require(wake.event(window,"example.app",now+elapsed,now+elapsed)==-1);}
            old[i]=delay;fresh[i]=expected?elapsed+result:delay;
            if(kind==6)require(wake.event(window,"example.app",now+1,now+1)<0);
            int cause=RunSignals.PART_NULL+i%5;
            boolean scope=kind!=1&&kind!=2&&kind!=6,unissued=kind!=7;
            boolean may=scope&&unissued&&n<2&&(cause==RunSignals.PART_NULL||cause==RunSignals.PART_CHANGED);
            require(PartialRecovery.retain(cause,n,scope,unissued)==may);
            if(scope&&unissued&&(cause==RunSignals.PART_NULL||cause==RunSignals.PART_CHANGED)){eligible++;if(may)retained++;}
            require(PartialRecovery.limit(cause)==(cause==RunSignals.PART_SIZE||cause==RunSignals.PART_TIME?2:6));
        }
        // New events should coalesce, but never move the original deadline.
        ObservationWake wake=new ObservationWake();ObservationWake.Slot slot=new ObservationWake.Slot();
        wake.arm(8,"app",1000,185,slot.arm(1000,185,32));
        require(wake.event(8,"app",1020,1020)==32);
        require(wake.event(8,"app",1050,1050)<0&&wake.settle(1052)==30);
        require(wake.event(8,"other",1070,1070)<0&&wake.settle(1082)==0);
        require(wake.event(8,"app",1183,1183)<0&&wake.settle(1183)==2&&wake.settle(1185)==0);
        wake.clear();require(wake.settle(1183)==0);
        require(slot.remaining(1184)==1&&slot.remaining(1184)==0);
        require(slot.arm(1400,390,32)==72);
        slot.clear();require(slot.remaining(1401)==0&&slot.arm(1500,85,32)==32);
        // Actual task ledger rejects duplicates, late replies and work after STOP.
        Live.Run run=new Live.Run("Open Menu",false,false,0,true);
        Live.Choice action=new Live.Choice("nav","Menu","menu");
        int tag=run.tag();require(run.reserve(tag,1,"scene",action));
        require(!run.reserve(tag,2,"scene",action));run.stop();require(!run.reserve(tag,3,"other",action));
        System.out.printf("recovery schedules=%d eligible_event_wakes=%d baseline_median_ms=%d baseline_p95_ms=%d optimized_median_ms=%d optimized_p95_ms=%d errors=0%n",
            trials,wakes,percentile(old,.5),percentile(old,.95),percentile(fresh,.5),percentile(fresh,.95));
        System.out.printf("policy eligible=%d retained=%d (bounded eligible retries, not end-to-end recovery rate); ledger STOP and duplicate guard OK%n",eligible,retained);
    }
}
