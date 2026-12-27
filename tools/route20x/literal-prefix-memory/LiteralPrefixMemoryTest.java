package nl.lokaal.aiknop;

final class LiteralPrefixMemoryTest {
    private static int checks;
    private static void must(boolean condition){checks++;if(!condition)throw new AssertionError("control "+checks);}
    private static final class H{
        final LiteralPrefixMemory m=new LiteralPrefixMemory();
        Object scope=new Object(),owner=new Object();
        long revision=1,t=1000;
        LiteralPrefixMemory.Session s;
        LiteralPrefixMemory.Fingerprint scene(String text){return m.scene(text);}
        void begin(String goal){owner=new Object();s=m.begin(scope,revision,owner,goal,++t,true);must(s!=null);}
        boolean obs(String text){return m.observe(s,owner,scope,revision,scene(text),++t,true);}
        LiteralPrefixMemory.Offer propose(String text){return m.propose(s,owner,scope,revision,scene(text),++t,true);}
        boolean claim(LiteralPrefixMemory.Offer o,String text){return m.claim(s,owner,scope,revision,o,scene(text),++t,true);}
        boolean accepted(LiteralPrefixMemory.Offer o,String scene,String label){
            return m.accepted(s,owner,scope,revision,o,scene(scene),label,++t,true);
        }
        boolean named(String text){return m.namedAccepted(s,owner,scope,revision,scene(text),++t,true);}
        boolean publish(String text,boolean proof){return m.publish(s,owner,scope,revision,scene(text),++t,true,proof);}
        void train(String goal){
            begin(goal);must(obs("home"));must(propose("home")==null);must(accepted(null,"home","Menu"));
            must(obs("menu"));must(accepted(null,"menu","Bibliotheek"));must(obs("list"));
            must(named("list"));must(publish("finished",true));
        }
        void first(String goal){begin(goal);must(obs("home"));}
        LiteralPrefixMemory.Offer firstOffer(String goal){
            first(goal);LiteralPrefixMemory.Offer o=propose("home");must(o!=null&&"Menu".equals(o.label()));return o;
        }
    }
    public static void main(String[] args){
        H h=new H();h.train("one");must(h.m.size()==1);
        LiteralPrefixMemory.Offer a=h.firstOffer("one");
        must(h.claim(a,"home"));must(h.accepted(a,"home","Menu"));must(h.obs("menu"));
        LiteralPrefixMemory.Offer b=h.propose("menu");must(b!=null&&"Bibliotheek".equals(b.label()));
        must(h.claim(b,"menu"));must(h.accepted(b,"menu","Bibliotheek"));must(h.obs("list"));
        must(h.propose("list")==null);must(h.named("list"));must(h.publish("finished",true));must(h.m.size()==1);
        // No exact-goal transfer, no starting state match by hash of label alone.
        h.first("different");must(h.propose("home")==null);h.m.abort(h.s);
        h.begin("one");must(h.obs("different screen"));must(h.propose("different screen")==null);h.m.abort(h.s);
        must(h.m.size()==1);
        // A stopped or interrupted run cannot publish or resume a proposal.
        a=h.firstOffer("one");h.m.abort(h.s);must(!h.claim(a,"home"));must(!h.publish("finished",true));
        must(h.m.size()==1);a=h.firstOffer("one");
        must(!h.accepted(a,"home","Menu"));must(h.m.size()==0);
        // 9 independent guard dimensions; only all-good may claim.
        for(int mask=0;mask<512;mask++){
            H q=new H();q.train("one");LiteralPrefixMemory.Offer o=q.firstOffer("one");
            boolean rightOwner=(mask&1)!=0,rightScope=(mask&2)!=0,rightRevision=(mask&4)!=0,
                fresh=(mask&8)!=0,elig=(mask&16)!=0,offer=(mask&32)!=0,
                sameScene=(mask&64)!=0,sameSession=(mask&128)!=0,notStopped=(mask&256)!=0;
            LiteralPrefixMemory.Session saved=q.s;
            LiteralPrefixMemory.Session session=sameSession?saved:null;
            if(!notStopped)q.m.abort(saved);
            q.t+=fresh?10:LiteralPrefixMemory.OFFER_MS+1;
            must(q.m.claim(session,rightOwner?q.owner:new Object(),rightScope?q.scope:new Object(),
                rightRevision?q.revision:q.revision+1,offer?o:null,q.scene(sameScene?"home":"bad"),q.t,elig)==(mask==511));
            if(mask==511){
                must(!q.claim(o,"home"));must(!q.accepted(o,"home","Menu"));must(q.m.size()==0);
            }
        }
        // Incorrect/stale/redrawn receipt cannot teach or replay any prefix.
        for(String bad:new String[]{"home","wrong","",null}){
            H q=new H();q.train("one");a=q.firstOffer("one");must(q.claim(a,"home"));must(q.accepted(a,"home","Menu"));
            must(!q.obs(bad));must(q.m.size()==0);must(q.propose("home")==null);
        }
        for(String label:new String[]{"menu","Menu ","Betalen","Verwijderen","Afspelen","Zoeken","Dossiers","",null}){
            H q=new H();q.first("one");must(!q.accepted(null,"home",label));must(!q.publish("goal",true));must(q.m.size()==0);
        }
        // No publication using fake terminal proof or without actual named receipt.
        for(int mask=0;mask<8;mask++){
            H q=new H();q.first("one");must(q.accepted(null,"home","Menu"));must(q.obs("menu"));
            boolean named=(mask&1)!=0,proof=(mask&2)!=0,distinct=(mask&4)!=0;
            if(named)must(q.named("menu"));
            must(q.publish(distinct?"finished":"home",proof)==(mask==7));must(q.m.size()==(mask==7?1:0));
        }
        H q=new H();q.first("one");must(q.named("home"));must(!q.publish("finished",true));
        // Repeated nodes, excessive prefix, unacknowledged movement.
        q=new H();q.first("one");must(q.accepted(null,"home","Menu"));must(q.obs("menu"));
        must(q.accepted(null,"menu","Info"));must(!q.obs("home"));
        q=new H();q.first("one");String prev="home";
        for(int i=1;i<=LiteralPrefixMemory.MAX_STEPS;i++){
            String next="screen"+i;must(q.accepted(null,prev,"Menu"));must(q.obs(next));prev=next;
        }
        must(!q.accepted(null,prev,"Info"));must(!q.publish("finished",true));
        q=new H();q.first("one");must(!q.obs("unsolicited"));must(!q.named("unsolicited"));
        // Expiration, bounded eviction, explicit policy/identity revocation.
        q=new H();q.train("one");q.t+=LiteralPrefixMemory.TTL_MS+1;q.first("one");must(q.propose("home")==null);must(q.m.size()==0);
        q=new H();for(int i=0;i<LiteralPrefixMemory.CAP+1;i++)q.train("goal"+i);
        must(q.m.size()==LiteralPrefixMemory.CAP);q.first("goal0");must(q.propose("home")==null);
        must(q.firstOffer("goal"+LiteralPrefixMemory.CAP)!=null);q.m.revoke();must(q.m.size()==0);
        q=new H();q.train("one");q.revision++;q.first("one");must(q.propose("home")==null);must(q.m.size()==0);
        q=new H();q.train("one");q.scope=new Object();q.first("one");must(q.propose("home")==null);must(q.m.size()==0);
        q=new H();q.train("one");q.t=1;must(q.m.begin(q.scope,q.revision,q.owner,"one",q.t,true)==null);must(q.m.size()==0);
        q=new H();q.train("one");q.first("one");q.t+=LiteralPrefixMemory.RUN_MS+1;must(q.propose("home")==null);
        q=new H();q.train("one");must(q.m.begin(q.scope,q.revision,q.owner,"one",++q.t,false)==null);must(q.m.size()==0);
        // Digest equality is exact, process-local, domain separated and bounded.
        q=new H();must(q.scene("home").equals(q.scene("home")));must(!q.scene("home").equals(q.scene("Home")));
        must(!q.scene("home").equals(new H().scene("home")));must(q.scene("")==null);must(q.scene("x".repeat(4097))==null);
        q.first("one");must(!q.m.observe(q.s,q.owner,q.scope,q.revision,new H().scene("home"),++q.t,true));
        q=new H();must(q.m.begin(q.scope,q.revision,q.owner,"x".repeat(1201),++q.t,true)==null);
        System.out.println("Literal prefix memory controls: "+checks);
    }
}
