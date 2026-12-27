package nl.lokaal.aiknop;
final class ComposerWaitBudgetTest {
    private static long checks;
    private static void check(boolean yes){checks++;if(!yes)throw new AssertionError("budget control "+checks);}
    public static void main(String[] args){
        long start=1000;
        for(boolean enabled:new boolean[]{false,true}){
            for(int w=-2;w<=245;w++){
                long first=w==-2?-1:start+w;
                boolean valid=first>=start&&first-start<=240;
                for(int age=-1;age<=481;age++){
                    long now=start+age;
                    long limit=!enabled||first<0?240:valid?240+w:-1;
                    boolean within=age>=0&&age<=limit&&(!enabled||first<0||age>=w);
                    check(ComposerWaitBudget.within(enabled,start,first,now)==within);
                    for(int retries=-1;retries<=3;retries++){
                        long want=within&&retries>=0&&retries<3&&limit-age>=20?Math.min(40,limit-age):0;
                        check(ComposerWaitBudget.delay(enabled,retries,start,first,now)==want);
                    }
                    check(ComposerWaitBudget.first(enabled,start,first,now,true)==
                        (enabled&&first<0&&age>=0&&age<=240?now:first));
                    check(ComposerWaitBudget.first(enabled,start,first,now,false)==first);
                }
            }
        }
        check(ComposerWaitBudget.within(true,100,330,560));
        check(!ComposerWaitBudget.within(true,100,330,571));
        check(!ComposerWaitBudget.within(true,100,341,342));
        check(!ComposerWaitBudget.within(false,100,330,341));
        check(!ComposerWaitBudget.within(true,100,330,329));
        check(ComposerWaitBudget.delay(true,3,100,330,560)==0);
        check(ComposerWaitBudget.first(true,100,-1,341,true)==-1);
        check(ComposerWaitBudget.first(true,100,330,400,true)==330);
        check(ComposerWaitBudget.within(true,Long.MAX_VALUE-240,Long.MAX_VALUE-10,Long.MAX_VALUE));
        check(!ComposerWaitBudget.within(true,Long.MAX_VALUE-240,Long.MAX_VALUE-10,Long.MIN_VALUE));
        check(!ComposerWaitBudget.within(true,-1,0,1));
        StopGate stop=new StopGate();long epoch=stop.epoch();
        check(ExactComposerHandoff.current(1,1,epoch,stop.epoch(),true,true,true,true,false,true));
        stop.pressed(1000);
        check(!ExactComposerHandoff.current(1,1,epoch,stop.epoch(),true,true,true,true,false,true));
        System.out.println("{\"composer_wait_budget_controls\":"+checks+",\"device_runs\":0}");
    }
}
