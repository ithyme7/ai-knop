package nl.lokaal.aiknop;
import java.util.concurrent.*;
/** Run the original failure case against the new event ordering, using one event loop. */
class LateSwipe {
 public static void main(String[] args) throws Exception {
   ScheduledExecutorService loop=Executors.newSingleThreadScheduledExecutor();
   try{
    for(int lag:new int[]{0,16,100,550,1100,-1}){
     FutureTask<String> finish=new FutureTask<>(()->"done");
     Trial t=new Trial();
     long token=t.begin(true);
     for(int i=0;i<3;i++){
      Trial.Step s=t.arm(token,i);
      t.observed(s,i==0);t.dispatched(s,()->{});
     }
     Trial.Step last=t.arm(token,3);
     CountDownLatch resolved=new CountDownLatch(1);
     if(!t.dispatched(last,()->{finish.run();resolved.countDown();}))throw new AssertionError();
     if(lag>=0)loop.schedule(()->t.observed(last,false),lag,TimeUnit.MILLISECONDS);
     ScheduledFuture<?> timeout=loop.schedule(()->{
       if(t.expire(last))resolved.countDown();
     },Trial.RECEIPT_MS,TimeUnit.MILLISECONDS);
     if(!resolved.await(4,TimeUnit.SECONDS))throw new AssertionError("no response");
     timeout.cancel(false);
     if((lag>=0)!=(finish.isDone() && t.taps==1 && t.swipes==3 && t.state()==Trial.State.DONE))
       throw new AssertionError(t.status());
     if(lag<0 && (t.state()!=Trial.State.MISSED || !t.status().equals("Swipe 3 niet ontvangen")))
       throw new AssertionError(t.status());
     System.out.println((lag<0?"absent":lag+" ms late")+" -> "+t.status());
    }
   }finally{loop.shutdownNow();}
 }
}
