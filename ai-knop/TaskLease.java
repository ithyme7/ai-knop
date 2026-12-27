package nl.lokaal.aiknop;

/** The link accepts new tasks for eight hours. Only the exact next
 * observation of an already active task can continue beyond that. */
final class TaskLease {
    final long until;
    private String run;
    private int tick;
    private long idle;
    private boolean ended;
    TaskLease(long until){this.until=until;}
    long deadline(){return Math.max(until,idle);}
    boolean owns(String id){return id!=null&&id.equals(run)&&tick>0&&!ended;}
    boolean available(long now){return now<deadline();}
    // The IME, task and panel may all clean up on the same STOP. Do not
    // overwrite a detailed stop already in the one-slot mailbox with an
    // empty second stop. A fresh request always re-arms cancellation.
    boolean redundantStop(String report){return ended&&"".equals(report);}
    boolean accept(long now,String kind,String id,int next,boolean task){
        if(!available(now))return false;
        if("bye".equals(kind)||"stop".equals(kind)){
            idle=tick=0;run=null;ended=true;return true;
        }
        if(!"step".equals(kind)||!task){
            if(now>=until)return false;
            ended=false;return true;
        }
        if(next==1&&now<until){run=id;tick=0;}
        if(run==null||!run.equals(id)||next!=tick+1||next>Live.TASK_TURNS)return false;
        tick=next;idle=now+Live.LIMIT_MS;ended=false;
        return true;
    }
}
