package nl.lokaal.aiknop;

import java.util.List;

public final class TestTrial {
    static int checks;
    static final List<Moves.Step> plan=Moves.parse(Proposal.DEMO);
    static void expect(boolean good){
        if(!good)throw new AssertionError("case "+checks);
        checks++;
    }
    static void never(){throw new AssertionError("Unexpected continuation");}
    static void startAndManual(){
        Trial.Launch launch=new Trial.Launch();
        expect(!launch.consume(0,20,false));
        long id=launch.issue(25);
        expect(launch.consume(id,30,false));
        expect(!launch.consume(id,31,false));
        expect(!launch.consume(launch.issue(33),34,true));
        expect(!launch.consume(launch.issue(45),44,false));
        expect(!launch.consume(launch.issue(49),5_000_000_049L,false));
        expect(!launch.consume(launch.issue(54)+1,58,false));
        expect(!launch.consume(54,58,false));
        Trial t=new Trial();
        expect(t.state()==Trial.State.READY);
        t.observed(null,true);t.observed(null,false);
        expect(t.taps==1 && t.swipes==1 && !t.running());
        expect(plan.size()==Trial.STEPS && plan.get(0).tap() && "Proefknop".equals(plan.get(0).label));
        for(int i=1;i<4;i++)expect(!plan.get(i).tap() && plan.get(i).v<plan.get(i).y);
        long token=t.begin(false);
        expect(t.taps==0 && t.swipes==0);
        t.observed(null,false);
        expect(t.swipes==0 && t.arm(token,1)==null && t.arm(token,-1)==null);
        t.stop();
        expect(t.arm(token,0)==null);
    }

    // Exercise both callback orders for every step together with the production
    // run queue. In 3.2, mask 8 lost the final ACTION_UP and left the count at 2.
    static void sequence(boolean live,int mask){
        Trial t=new Trial();Moves.Run queue=new Moves.Run();
        long token=t.begin(live),run=queue.begin(plan);
        int[] callbacks={0};
        Trial.Step previous=null;
        for(int i=0;i<Trial.STEPS;i++){
            int position=i;
            expect(t.current(token)&&t.live()==live&&queue.index==i);
            Moves.Step move=queue.take(run,true);
            expect(move!=null);
            Trial.Step receipt=t.arm(token,i);
            expect(t.waiting(receipt)&&t.arm(token,i)==null);
            Runnable next=()->{
                expect(callbacks[0]++==position);
                expect(queue.finish(run,position,true)==(position<3));
            };
            t.observed(previous,move.tap());
            t.observed(receipt,!move.tap());
            expect(!t.expire(previous)&&!t.expire(receipt)&&i==t.taps+t.swipes);
            if((mask&(1<<i))!=0){
                expect(t.dispatched(receipt,next));
                expect(t.waiting(receipt) && t.status().contains("controleren"));
                expect(!t.dispatched(receipt,TestTrial::never));
                expect(t.taps+t.swipes==i && callbacks[0]==i && queue.index==i);
                expect(queue.take(run,true)==null);
                t.observed(receipt,move.tap());
            }else{
                t.observed(receipt,move.tap());
                t.observed(receipt,move.tap());
                expect(t.taps+t.swipes==i+1 && callbacks[0]==i && queue.index==i);
                expect(!t.expire(receipt));
                expect(!t.dispatched(receipt,next));
            }
            t.observed(receipt,move.tap());
            expect(!t.dispatched(receipt,TestTrial::never));
            expect(!t.expire(receipt)&&callbacks[0]==i+1 && !t.waiting(receipt));
            expect(t.taps==1 && t.swipes==i);
            previous=receipt;
        }
        expect(!queue.active() && t.state()==Trial.State.DONE);
        expect(t.status().contains(live?"Gelukt":"Lokale demo"));
        t.stop();t.observed(null,true);t.observed(null,false);
        expect(t.taps==1 && t.swipes==3 && t.state()==Trial.State.DONE);
    }
    static void interrupt(boolean live,int cut,int phase){
        Trial t=new Trial();
        long token=t.begin(live);
        for(int i=0;i<cut;i++){
            Trial.Step s=t.arm(token,i);
            t.observed(s,i==0);
            t.dispatched(s,()->{});
        }
        Trial.Step receipt=t.arm(token,cut);
        expect(t.waiting(receipt));
        if(phase==1)t.observed(receipt,cut==0);
        if(phase==2||phase==3)expect(t.dispatched(receipt,TestTrial::never));
        if(phase==3){
            expect(t.expire(receipt));
            expect(t.state()==Trial.State.MISSED && t.taps+t.swipes==cut);
            expect(t.status().equals(cut==0?"Tik niet ontvangen":"Swipe "+cut+" niet ontvangen"));
        }else{
            t.stop();
            expect(t.state()==Trial.State.STOPPED);
        }
        int count=t.taps+t.swipes;
        t.observed(receipt,cut==0);
        expect(!t.dispatched(receipt,TestTrial::never)&&!t.expire(receipt));
        expect(!t.current(token) && t.taps+t.swipes==count);
        long next=t.begin(live);
        Trial.Step fresh=t.arm(next,0);
        t.observed(receipt,cut==0);
        expect(!t.dispatched(receipt,TestTrial::never)&&!t.expire(receipt));
        expect(t.waiting(fresh)&&t.taps==0&&t.swipes==0);
        expect(t.arm(token,0)==null && !t.current(token));
    }
    public static void main(String[] args){
        startAndManual();
        for(boolean live:new boolean[]{false,true}){
            for(int mask=0;mask<16;mask++)sequence(live,mask);
            for(int cut=0;cut<4;cut++)for(int phase=0;phase<4;phase++)interrupt(live,cut,phase);
        }
        System.out.println(checks+" trial checks OK (16 event orders per mode, late and duplicate input, timeouts, STOP, restart)");
    }
}
