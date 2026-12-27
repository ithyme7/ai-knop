package nl.lokaal.aiknop;

final class PrefixSceneRequeueTest {
    private static final Object owner=new Object(),request=new Object(),scope=new Object(),session=new Object();
    private static final LiteralPrefixMemory memory=new LiteralPrefixMemory();
    private static final LiteralPrefixMemory.Fingerprint scene=memory.scene("complete fixture view"),other=memory.scene("different view");
    private static int checks;
    private static void must(boolean yes){checks++;if(!yes)throw new AssertionError("check "+checks);}
    private static LiteralPrefixReobserve.Stamp stamp(long time,long w,int c,int bad){
        return new LiteralPrefixReobserve.Stamp(bad==1?new Object():owner,bad==2?new Object():request,bad==3?new Object():scope,bad==4?new Object():session,
            bad==5?2:1,time,bad==6?2:1,bad==7?2:1,bad==8?2:1,bad==9?2:1,bad==10?2:1,bad==11?2:1,w,c,
            bad==12?2:1,bad==13?2:1,bad==14?1:0,bad==15?1:0,bad==16?101:100,bad==17?101:100);
    }
    private static LiteralPrefixReobserve.Ticket ticket(){
        LiteralPrefixReobserve.Ticket t=LiteralPrefixReobserve.create(stamp(100,10,10,0),scene,90,9,10,1,1);must(t!=null);return t;
    }
    public static void main(String[] args){
        LiteralPrefixReobserve.Ticket t=ticket();must(t.start(stamp(135,10,10,0),true));must(t.complete(stamp(150,10,10,0),scene,true));
        t=ticket();must(t.requeueScene(stamp(135,11,10,0),null,true));must(!t.requeueScene(stamp(145,12,10,0),null,true));
        must(t.start(stamp(170,11,10,0),true));must(t.complete(stamp(180,11,10,0),scene,true));
        t=ticket();must(t.start(stamp(135,10,10,0),true));must(t.requeueScene(stamp(150,10,11,0),scene,true));must(t.start(stamp(185,10,11,0),true));
        must(t.complete(stamp(200,10,11,0),scene,true));must(!t.complete(stamp(201,10,11,0),scene,true));
        // Every authority dimension still binds both retries.
        for(int i=1;i<=17;i++){
            t=ticket();must(!t.requeueScene(stamp(135,11,10,i),null,true));
            t=ticket();must(t.start(stamp(135,10,10,0),true));must(!t.requeueScene(stamp(150,10,11,i),scene,true));
            t=ticket();must(t.requeueScene(stamp(135,11,10,0),null,true));must(!t.start(stamp(170,11,10,i),true));
        }
        for(long w=8;w<=13;w++)for(int c=8;c<=13;c++)for(int root=0;root<=1;root++){
            t=ticket();boolean expected=root==1&&(w==11&&c==10||w==10&&c==11);
            must(t.requeueScene(stamp(135,w,c,0),null,root==1)==expected);
        }
        t=ticket();must(!t.requeueScene(stamp(135,11,10,0),scene,true));
        t=ticket();must(t.start(stamp(135,10,10,0),true));must(!t.requeueScene(stamp(150,10,11,0),null,true));must(!t.requeueScene(stamp(150,10,11,0),other,true));
        must(!t.complete(stamp(150,10,11,0),scene,true));
        t=ticket();must(!t.requeueScene(stamp(99,11,10,0),null,true));must(!t.requeueScene(stamp(341,11,10,0),null,true));
        t=ticket();must(t.requeueScene(stamp(330,11,10,0),null,true));must(!t.start(stamp(365,11,10,0),true));
        t=ticket();must(t.requeueScene(stamp(140,11,10,0),null,true));must(t.start(stamp(180,11,10,0),true));must(!t.complete(stamp(681,11,10,0),scene,true));
        t=ticket();must(t.requeueScene(stamp(140,11,10,0),null,true));must(t.start(stamp(180,11,10,0),true));must(!t.complete(stamp(200,11,10,0),scene,false));
        t=ticket();must(t.requeueScene(stamp(140,11,10,0),null,true));must(t.start(stamp(180,11,10,0),true));must(!t.complete(stamp(200,11,10,0),other,true));
        t=ticket();must(t.requeueScene(stamp(140,11,10,0),null,true));must(t.start(stamp(180,11,10,0),true));must(!t.complete(stamp(200,12,10,0),scene,true));
        System.out.println("prefix scene requeue controls passed: "+checks);
    }
}
