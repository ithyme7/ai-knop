package nl.lokaal.aiknop;

/** Exclusive monotonic times. No app, task, input or screen values. */
final class RunTiming {
    static final int CORE=0,APP=1,SCAN=2,IMAGE=3,DECISION=4,REVIEW=5,SHARE=6,
        PAUSE=7,RECOVERY=8,PREVIEW=9,WATCH=10,ANSWER=11,SIZE=12;
    private final long[] totals=new long[SIZE];
    private long since;
    private int current;
    RunTiming(long start){since=start;}
    void enter(int stage,long now){
        if(stage<0||stage>=SIZE||now<since)throw new IllegalArgumentException();
        totals[current]+=now-since;
        since=now;current=stage;
    }
    long[] values(long now){
        enter(current,now);
        return totals.clone();
    }
    static int signal(int stage){
        switch(stage){
        case REVIEW:return 1;
        case SHARE:return 2;
        case PAUSE:return 3;
        case ANSWER:return 4;
        default:return 5;
        }
    }
}
