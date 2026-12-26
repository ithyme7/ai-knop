package nl.lokaal.aiknop;

/** State for the fixed, user-started, one-tap practice exercise. */
final class Trial {
    // A user launch belongs to just one new activity, never to a restored task.
    static final class Launch {
        private long ticket;
        long issue(long now) { return ticket=now; }
        boolean consume(long request,long now,boolean restored) {
            long expected=ticket;
            ticket=0;
            return !restored && request>0 && request==expected && now>=request
                && now-request<5_000_000_000L;
        }
    }
    enum State { READY, RUNNING, DONE, STOPPED, MISSED }
    static final int STEPS=4;
    static final long RECEIPT_MS=1400;

    // A view event and a dispatch callback can arrive in either order. The Step
    // object identifies exactly one attempt, even across a stop and restart.
    static final class Step {
        final int index;
        private boolean seen;
        private Runnable after;
        private Step(int index){this.index=index;}
    }

    private long serial;
    private State state=State.READY;
    private boolean live;
    private int confirmed;
    private Step active;
    int taps,swipes;

    State state(){return state;}
    boolean live(){return live;}
    boolean running(){return state==State.RUNNING;}
    boolean current(long token){return running() && serial==token;}
    Step active(){return active;}
    boolean waiting(Step step){return step!=null && step==active && running();}

    long begin(boolean live){
        release();
        this.live=live;
        taps=swipes=confirmed=0;
        state=State.RUNNING;
        return ++serial;
    }
    Step arm(long token,int position){
        if(!current(token) || active!=null || confirmed!=position || position>=STEPS)return null;
        return active=new Step(position);
    }
    // Called only by the actual button and swipe view. In manual mode every
    // valid movement still counts. During the exercise each step counts once.
    void observed(Step step,boolean tap){
        if(state==State.READY && step==null){
            if(tap)taps++;else swipes++;
            return;
        }
        if(!waiting(step) || step.seen || (step.index==0)!=tap)return;
        if(tap)taps++;else swipes++;
        step.seen=true;
        advance(step);
    }
    // Returns true only when the view has yet to confirm this step.
    boolean dispatched(Step step,Runnable next){
        if(!waiting(step) || step.after!=null || next==null)return false;
        step.after=next;
        advance(step);
        return waiting(step);
    }
    private void advance(Step step){
        if(!step.seen || step.after==null)return;
        Runnable next=step.after;
        release();
        if(++confirmed==STEPS)state=State.DONE;
        next.run();
    }
    private void release(){
        if(active!=null)active.after=null;
        active=null;
    }
    boolean expire(Step step){
        if(!waiting(step) || step.after==null || step.seen)return false;
        release();
        state=State.MISSED;
        return true;
    }
    void stop(){
        if(!running())return;
        release();state=State.STOPPED;
    }
    String status(){
        switch(state){
            case DONE:return live?"Gelukt · 1 tik en 3 swipes":"Lokale demo klaar";
            case STOPPED:return "Gestopt · de reeks is gewist";
            case MISSED:return confirmed==0?"Tik niet ontvangen":"Swipe "+confirmed+" niet ontvangen";
            case RUNNING:
                if(active!=null && active.after!=null)return "Ontvangst controleren…";
                if(confirmed==0)return active==null?"De proef begint…":"De app tikt…";
                return "De app veegt · "+confirmed+" van 3";
            default:return "Klaar om te oefenen";
        }
    }
}
