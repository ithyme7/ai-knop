package nl.lokaal.aiknop;
final class LiteralPrefixReobserveTest {
    private static int checks;
    private static void must(boolean v){checks++;if(!v)throw new AssertionError("prefix reobserve control "+checks);}
    private static final Object owner=new Object(),request=new Object(),scope=new Object(),session=new Object();
    private static final LiteralPrefixMemory memory=new LiteralPrefixMemory();
    private static final LiteralPrefixMemory.Fingerprint scene=memory.scene("exact synthetic scene"),changed=memory.scene("changed scene");
    private static LiteralPrefixReobserve.Stamp stamp(long now,int change){
        return new LiteralPrefixReobserve.Stamp(change==1?new Object():owner,change==2?new Object():request,
            change==3?new Object():scope,change==4?new Object():session,change==5?2:1,now,change==6?8:7,
            change==7?4:3,change==8?12:11,change==9?3:2,change==10?2:1,change==11?2:1,
            change==12?21:20,change==13?31:30,change==14?3:2,change==15?5:4,
            change==16?1:0,change==17?1:0,change==18?101:100,change==19?101:100);
    }
    private static LiteralPrefixReobserve.Ticket ticket(){
        return LiteralPrefixReobserve.create(stamp(100,0),scene,80,19,30,2,4);
    }
    public static void main(String[] args){
        for(int w=17;w<=21;w++)for(int c=27;c<=31;c++)for(int u=1;u<=3;u++)for(int v=3;v<=5;v++){
            int dw=20-w,dc=30-c;
            boolean expect=dw>=0&&dw<=2&&dc>=0&&dc<=2&&dw+dc>=1&&dw+dc<=3&&u==2&&v==4;
            must((LiteralPrefixReobserve.create(stamp(100,0),scene,80,w,c,u,v)!=null)==expect);
        }
        must(LiteralPrefixReobserve.create(stamp(100,0),null,80,19,30,2,4)==null);
        must(LiteralPrefixReobserve.create(null,scene,80,19,30,2,4)==null);
        for(int i=-1;i<=501;i++){
            boolean expected=i>=0&&i<=500;
            must((LiteralPrefixReobserve.create(stamp(600,0),scene,600-i,19,30,2,4)!=null)==expected);
        }
        for(int change=1;change<=19;change++){
            LiteralPrefixReobserve.Ticket t=ticket();must(t!=null);must(!t.start(stamp(135,change),true));
            must(!t.start(stamp(136,0),true));must(!t.complete(stamp(140,0),scene,true));
            t=ticket();must(t.start(stamp(135,0),true));must(!t.complete(stamp(140,change),scene,true));
            must(!t.complete(stamp(140,0),scene,true));
        }
        for(int i=-1;i<=241;i++){
            LiteralPrefixReobserve.Ticket t=ticket();must(t.start(stamp(100+i,0),true)==(i>=0&&i<=240));
        }
        for(int i=134;i<=601;i++){
            LiteralPrefixReobserve.Ticket t=ticket();must(t.start(stamp(135,0),true));
            must(t.complete(stamp(i,0),scene,true)==(i>=135&&i<=600));
            must(!t.complete(stamp(i,0),scene,true));
        }
        LiteralPrefixReobserve.Ticket t=ticket();must(!t.start(stamp(135,0),false));
        t=ticket();must(!t.complete(stamp(140,0),scene,true));
        t=ticket();must(t.start(stamp(135,0),true));must(!t.start(stamp(136,0),true));must(!t.complete(stamp(140,0),scene,true));
        t=ticket();must(t.start(stamp(135,0),true));must(!t.complete(stamp(140,0),changed,true));
        t=ticket();must(t.start(stamp(135,0),true));must(!t.complete(stamp(140,0),new LiteralPrefixMemory().scene("exact synthetic scene"),true));
        t=ticket();must(t.start(stamp(135,0),true));must(!t.complete(stamp(140,0),scene,false));
        t=ticket();must(t.start(stamp(135,0),true));must(!t.complete(stamp(140,0),null,true));
        t=ticket();must(t.start(stamp(135,0),true));must(t.complete(stamp(140,0),memory.scene("exact synthetic scene"),true));
        System.out.println("Literal prefix reobserve controls: "+checks);
    }
}
