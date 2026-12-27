package nl.lokaal.aiknop;

/** A one-shot scheduling hint; never an observation or action receipt.
 * Uses uptime for both deadlines and event timestamps. A missed event keeps
 * the original fallback intact. No event can extend a wait. */
final class ObservationWake {
    private int window=-1;
    private String pkg;
    private long since,due;
    private int quiet;
    private boolean woken;
    void arm(int window,String pkg,long now,int delay,int quiet){
        this.window=window;this.pkg=pkg;since=now;due=now+delay;
        this.quiet=quiet;woken=false;
    }
    void clear(){window=-1;pkg=null;woken=false;}
    int event(int window,CharSequence pkg,long time,long now){
        if(woken||this.pkg==null||window!=this.window||pkg==null||!this.pkg.contentEquals(pkg)||
           time<since||time>now||now+quiet>=due)return -1;
        woken=true;
        return quiet;
    }
}
