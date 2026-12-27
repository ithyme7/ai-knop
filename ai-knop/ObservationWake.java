package nl.lokaal.aiknop;

/** A one-shot scheduling hint; never an observation or action receipt.
 * Uses uptime for both deadlines and event timestamps. A missed event keeps
 * the original fallback intact. No event can extend a wait. */
final class ObservationWake {
    // An event can arrive while a producer is still adding children. Keep
    // the original timer if a probe returns too soon. Allow only one
    // early probe per slot, with a longer quiet period after misses.
    static final class Slot {
        private long due;
        private int misses;
        void clear(){due=0;misses=0;}
        int arm(long now,int delay,int quiet){
            due=now+delay;
            return Math.min(165,quiet+40*misses);
        }
        int remaining(long now){
            int rest=due>now?(int)(due-now):0;
            due=0;
            if(rest>0)misses++;
            return rest;
        }
    }
    private int window=-1;
    private String pkg;
    private long since,due,last;
    private int quiet;
    private boolean woken;
    void arm(int window,String pkg,long now,int delay,int quiet){
        this.window=window;this.pkg=pkg;since=now;due=now+delay;
        this.quiet=quiet;woken=false;
    }
    void clear(){window=-1;pkg=null;woken=false;}
    int event(int window,CharSequence pkg,long time,long now){
        if(this.pkg==null||window!=this.window||pkg==null||!this.pkg.contentEquals(pkg)||
           time<since||time>now||now>=due)return -1;
        last=now;
        if(woken||now+quiet>=due)return -1;
        woken=true;
        return quiet;
    }
    // Successive events only update the timestamp. The callback will run
    // no later than its original timer, even during continuous animation.
    int settle(long now){
        return woken?(int)Math.max(0,Math.min(last+quiet,due)-now):0;
    }
}
