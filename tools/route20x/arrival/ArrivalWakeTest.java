package nl.lokaal.aiknop;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.Comparator;
import java.util.List;
import java.util.PriorityQueue;
import java.util.function.LongToIntFunction;

/** Virtual-time event schedule; no Android runtime or timing measurements. */
final class ArrivalWakeTest {
    private static int assertions;
    static void check(boolean ok,String message){assertions++;if(!ok)throw new AssertionError(message);}
    static final class Job {
        final long due,order;
        final Runnable work;
        Job(long due,long order,Runnable work){this.due=due;this.order=order;this.work=work;}
    }
    static final class Loop implements ArrivalWake.Queue {
        long time,order;
        final PriorityQueue<Job> jobs=new PriorityQueue<>(Comparator.<Job>comparingLong(x->x.due).thenComparingLong(x->x.order));
        public long now(){return time;}
        public void postAt(Runnable work,long due){jobs.add(new Job(due,order++,work));}
        public void remove(Runnable work){jobs.removeIf(x->x.work==work);}
        void runTo(long until){
            while(!jobs.isEmpty()&&jobs.peek().due<=until){
                Job next=jobs.remove();time=Math.max(time,next.due);next.work.run();
            }
            time=Math.max(time,until);
        }
        void run(){int guard=0;while(!jobs.isEmpty()){check(++guard<500,"runaway callbacks");runTo(jobs.peek().due);}}
        void busy(long ms){time+=ms;}
    }

    static final class Sim {
        static final String APP="fixture.reader";
        final Loop loop=new Loop();
        final ArrivalWake wake;
        final LongToIntFunction foreground;
        final int settle,cost;
        final boolean candidate;
        final List<Long> polls=new ArrayList<>(),samples=new ArrayList<>();
        boolean active=true;
        long finished=-1,stopped=-1;
        int bound=-1,checks,failures,afterStop;
        boolean good,early;
        Sim(boolean candidate,LongToIntFunction foreground,int settle,int cost){
            this.candidate=candidate;this.foreground=foreground;this.settle=settle;this.cost=cost;
            wake=new ArrivalWake(loop);
            if(candidate)wake.begin(APP,0,settle);
            schedule(70);
        }
        void schedule(long ms){
            if(candidate&&wake.armed())wake.waitFor(ms,this::poll);
            else loop.postAt(this::poll,loop.now()+ms);
        }
        void poll(){
            if(!active)return;
            polls.add(loop.now());checks++;
            // Cost is a deliberately injected interval, not IPC timing.
            long started=loop.now();
            loop.busy(cost);
            if(candidate)wake.notePoll(started);
            int window=foreground.applyAsInt(loop.now());
            if(window<0){
                if(++failures<24)schedule(FixtureTiming.wakeDelay(failures));
                else {active=false;wake.cancel();finished=loop.now();}
                return;
            }
            wake.cancel();bound=window;
            loop.postAt(this::scan,loop.now()+settle);
        }
        boolean checkWindow(int window,boolean bind){
            if(!active){afterStop++;return false;}
            samples.add(loop.now());checks++;
            loop.busy(cost);
            if(foreground.applyAsInt(loop.now())!=window)return false;
            if(bind)bound=window;
            return true;
        }
        void event(long delivered,long stamp,String pkg,int id){
            loop.postAt(()->{
                if(!candidate||!active)return;
                wake.changed(pkg,id,stamp,true);
                wake.event(pkg,id,stamp,this::checkWindow,()->{early=true;scan();});
            },delivered);
        }
        void changed(long delivered,long stamp,String pkg,int id,boolean state){
            loop.postAt(()->{if(candidate&&active)wake.changed(pkg,id,stamp,state);},delivered);
        }
        void stop(long at){
            loop.postAt(()->{active=false;stopped=loop.now();wake.cancel();},at);
        }
        void scan(){
            if(!active){return;} // the same run/tag check as the ordinary delay.
            good=bound>=0&&foreground.applyAsInt(loop.now())==bound;
            finished=loop.now();
            active=false;wake.cancel();
        }
        void run(){
            loop.run();check(samples.size()<=2,"extra checks > 2");
            check(afterStop==0,"probe after STOP");
            check(!wake.armed(),"launch leaked");
        }
    }

    private static Sim stable(boolean candidate,int ready,int settle,int cost,int deliveryDelay,boolean event){
        Sim s=new Sim(candidate,t->t>=ready?41:-1,settle,cost);
        if(event)s.event(ready+deliveryDelay,ready,Sim.APP,41);
        s.run();return s;
    }

    static final class Metrics {
        int cases,improved,equal,regressed,probePairs,exact,baselineChecks,candidateChecks,maxGain,maxRegression;
        long baselineMs,candidateMs;
        void add(Sim b,Sim c){
            check(b.good&&c.good,"expected stable foreground");
            check(b.finished>=0&&c.finished>=0,"missing scan");
            cases++;exact+=c.good?1:0;baselineChecks+=b.checks;candidateChecks+=c.checks;
            baselineMs+=b.finished;candidateMs+=c.finished;
            int gain=(int)(b.finished-c.finished);
            if(gain>0)improved++;else if(gain<0)regressed++;else equal++;
            if(c.early)probePairs++;
            maxGain=Math.max(maxGain,gain);maxRegression=Math.max(maxRegression,-gain);
        }
        String json(){return "{\"cases\":"+cases+",\"correct_fixture_scans\":"+exact+
            ",\"improved\":"+improved+",\"equal\":"+equal+",\"regressed\":"+regressed+
            ",\"early_confirmed\":"+probePairs+",\"baseline_virtual_ms\":"+baselineMs+
            ",\"candidate_virtual_ms\":"+candidateMs+",\"baseline_foreground_checks\":"+baselineChecks+
            ",\"candidate_foreground_checks\":"+candidateChecks+",\"maximum_virtual_gain_ms\":"+maxGain+
            ",\"maximum_virtual_regression_ms\":"+maxRegression+"}";}
    }

    static void sameFallback(Sim b,Sim c,String label){
        b.run();c.run();
        check(b.polls.equals(c.polls),label+" changed baseline polls");
        check(b.finished==c.finished&&b.good==c.good&&b.bound==c.bound,label+" changed outcome/time");
        check(!c.early,label+" used event as receipt");
    }

    static int controls(){
        int cases=0;
        // Derive an eligible gap from the pinned baseline schedule. All
        // untrusted/splash cases actually have an opportunity to wake.
        int gainAt=-1;
        for(int t=300;t<2000;t+=5)if(stable(true,t,80,0,0,true).early){gainAt=t;break;}
        check(gainAt>=0,"no possible advance on stable fixture");
        final int at=gainAt;
        final LongToIntFunction visible=t->t>=at?41:-1;
        for(int variant=0;variant<7;variant++){
            Sim b=new Sim(false,visible,80,0),c=new Sim(true,visible,80,0);
            switch(variant){
                case 0:break; // no event
                case 1:c.event(at,at,"fixture.other",41);break;
                case 2:c.event(at,-1,Sim.APP,41);break; // stale
                case 3:c.event(at,at+1,Sim.APP,41);break; // future
                case 4:c.event(at,at,Sim.APP,-1);break;
                case 5:c.event(at,at,Sim.APP,99);break; // wrong actual window
                case 6:c.event(at,at,null,41);break;
                default:throw new AssertionError();
            }
            sameFallback(b,c,"untrusted "+variant);
            check(c.samples.size()==(variant==5?1:0),"wrong event filtering "+variant);cases++;
        }
        // The invalid-window event really attempted a read, not a fake
        // pass caused by insufficient time before the next poll.
        final int eventAt=gainAt;
        LongToIntFunction ready=t->t>=eventAt?41:-1;
        for(int variant=0;variant<4;variant++){
            Sim b=new Sim(false,ready,80,0),c=new Sim(true,ready,80,0);
            c.event(eventAt,eventAt,Sim.APP,41);
            long changed=eventAt+45;
            if(variant==0)c.changed(changed,changed,Sim.APP,41,false); // content/scroll
            if(variant==1)c.changed(changed,changed,"fixture.other",99,true); // foreground
            if(variant==2)c.event(changed,changed,Sim.APP,41); // repeated state event
            if(variant==3)c.changed(changed,changed,Sim.APP,41,true); // window change
            sameFallback(b,c,"disruption "+variant);
            check(c.samples.size()==1,"disruption did not discard second check");cases++;
        }
        // Splash is observed at the first probe, but disappears before the
        // second; fallback at its original time binds the stable window.
        LongToIntFunction splash=t->t<eventAt?-1:t<eventAt+50?73:41;
        Sim b=new Sim(false,splash,80,0),c=new Sim(true,splash,80,0);
        c.event(eventAt,eventAt,Sim.APP,73);
        sameFallback(b,c,"transient splash");
        check(c.samples.size()==2&&c.bound==41,"bound a transient splash");cases++;
        // Matching event for a never-readable/denied window. Ordinary budget
        // exhausts, no final scan, no accepted bind and exactly 24 polls.
        b=new Sim(false,t->-1,80,0);c=new Sim(true,t->-1,80,0);
        for(int t=eventAt;t<4200;t+=10)c.event(t,t,Sim.APP,41);
        sameFallback(b,c,"event storm with blocked window");
        check(!c.good&&c.polls.size()==24&&c.samples.size()==1,"repeated early probes");cases++;
        // With STOP before the first sample, between the two samples, or
        // exactly before a baseline fallback, not even a matching event can
        // resume the task. Exercise cancellation and old callback identity.
        for(int delta:new int[]{5,30,65}){
            c=new Sim(true,ready,80,0);
            c.event(eventAt,eventAt,Sim.APP,41);c.stop(eventAt+delta);
            c.event(eventAt+delta+1,eventAt+delta+1,Sim.APP,41);
            c.run();check(c.finished==-1&&c.stopped>=0&&c.bound==-1,"STOP during early route");cases++;
        }
        // Owner replaces a pending launch/epoch. Even a retained stale
        // Runnable cannot run the old fallback or the old probe.
        Loop q=new Loop();ArrivalWake w=new ArrivalWake(q);final int[] got={0};
        w.begin(Sim.APP,0,80);w.notePoll(q.now());w.waitFor(300,()->got[0]+=100);
        w.event(Sim.APP,41,0,(id,bind)->{got[0]+=10;return true;},()->got[0]+=1000);
        Runnable staleEarly=q.jobs.peek().work;
        q.runTo(5);w.begin("fixture.new",q.now(),80);w.waitFor(200,()->got[0]++);
        staleEarly.run();q.run();
        check(got[0]==1,"old owner callback resumed");w.cancel();cases++;
        // A stale event delivered after the first sample cannot cancel a
        // valid early check. A current content event in another window
        // cannot cancel it either; all actual foreground checks remain.
        c=new Sim(true,ready,80,0);c.event(eventAt,eventAt,Sim.APP,41);
        c.changed(eventAt+35,eventAt-1,Sim.APP,41,false);
        c.changed(eventAt+45,eventAt+45,"fixture.other",99,false);
        c.run();check(c.early&&c.good,"unrelated/stale change invalidated");cases++;
        // Slow owner loop consumes the entire gap before a queued probe
        // executes. It skips both probes rather than double-reading.
        q=new Loop();w=new ArrivalWake(q);final int[] counts={0,0};
        w.begin(Sim.APP,0,80);w.notePoll(q.now());w.waitFor(300,()->counts[0]++);
        w.event(Sim.APP,41,0,(id,bind)->{counts[1]++;return true;},()->counts[1]+=100);
        q.busy(290);q.run();check(Arrays.equals(counts,new int[]{1,0}),"late queue double probe");w.cancel();cases++;
        // Candidate first sample can synchronously revoke ownership.
        q=new Loop();final ArrivalWake revoke=new ArrivalWake(q);
        revoke.begin(Sim.APP,0,80);revoke.notePoll(q.now());revoke.waitFor(300,()->{throw new AssertionError("revoked fallback");});
        revoke.event(Sim.APP,41,0,(id,bind)->{revoke.cancel();return true;},()->{throw new AssertionError("revoked ready");});
        q.run();check(!revoke.armed(),"reentrant revoke");cases++;
        // Unknown measurement and high-water costs forbid the optional
        // read even in a long wait. No earlier task supplies an estimate.
        for(int cost:new int[]{-1,41,120}){
            q=new Loop();w=new ArrivalWake(q);
            final int[] seen={0,0};
            w.begin(Sim.APP,0,80);
            if(cost>=0){q.busy(cost);w.notePoll(0);}
            w.waitFor(300,()->seen[0]++);
            w.event(Sim.APP,41,q.now(),(id,bind)->{seen[1]++;return true;},()->seen[1]+=100);
            q.run();check(Arrays.equals(seen,new int[]{1,0}),"unknown/slow estimate permitted extra read");w.cancel();cases++;
        }
        // Unpredictably slow first optional read can overrun its estimate.
        // Never start the second sample, and never replay the fallback.
        q=new Loop();w=new ArrivalWake(q);final Loop slow=q;
        final int[] spike={0,0};
        w.begin(Sim.APP,0,80);w.notePoll(0);w.waitFor(300,()->spike[0]++);
        w.event(Sim.APP,41,0,(id,bind)->{spike[1]++;slow.busy(350);return true;},()->spike[1]+=100);
        q.run();check(Arrays.equals(spike,new int[]{1,1}),"cost spike doubled attempt");w.cancel();cases++;
        return cases;
    }

    public static void main(String[] args){
        int controls=controls();
        // These are intentionally uniform synthetic readiness times, not an
        // observed launch distribution. Separate text/visual and injected cost.
        System.out.print("{\"measurement\":\"virtual_arrival_scheduler\",\"device_runs\":0,\"actual_model_calls\":0,\"groups\":[");
        boolean first=true;
        for(int settle:new int[]{80,145})for(int cost:new int[]{0,10,40,120})
            for(int delivery:new int[]{0,40}){
                Metrics m=new Metrics();
                for(int at=0;at<=4000;at+=5){
                    Sim b=stable(false,at,settle,cost,delivery,true);
                    Sim c=stable(true,at,settle,cost,delivery,true);
                    m.add(b,c);
                    if(cost<=40)check(c.finished<=b.finished,"constant affordable probes should not regress");
                    if(cost>40)check(c.finished==b.finished&&c.samples.isEmpty(),"expensive checks must abstain");
                }
                if(!first)System.out.print(",");first=false;
                System.out.print("{\"settle_ms\":"+settle+",\"injected_read_cost_ms\":"+cost+
                    ",\"injected_event_delivery_ms\":"+delivery+",\"metrics\":"+m.json()+"}");
            }
        System.out.println("],\"control_cases\":"+controls+",\"assertions\":"+assertions+"}");
    }
}
