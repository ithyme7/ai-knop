package nl.lokaal.aiknop;

final class LiteralAlternativeStartsTest {
    private static int checks;
    static void must(boolean v){checks++;if(!v)throw new AssertionError("alternative control "+checks);}
    static final class H{
        final LiteralPrefixMemory m;
        final Object scope=new Object();
        Object owner;
        long t=1000,rev=1;
        LiteralPrefixMemory.Session s;
        H(boolean enabled){m=new LiteralPrefixMemory(enabled);}
        LiteralPrefixMemory.Fingerprint f(String a){return m.scene(a);}
        void start(String goal,String initial){
            owner=new Object();s=m.begin(scope,rev,owner,goal,++t,true);must(s!=null);must(obs(initial));
        }
        boolean obs(String a){return m.observe(s,owner,scope,rev,f(a),++t,true);}
        LiteralPrefixMemory.Offer offer(String a){return m.propose(s,owner,scope,rev,f(a),++t,true);}
        boolean claim(LiteralPrefixMemory.Offer o,String a){return m.claim(s,owner,scope,rev,o,f(a),++t,true);}
        boolean accept(LiteralPrefixMemory.Offer o,String a,String label){return m.accepted(s,owner,scope,rev,o,f(a),label,++t,true);}
        boolean named(String a){return m.namedAccepted(s,owner,scope,rev,f(a),++t,true);}
        boolean publish(boolean proof){return m.publish(s,owner,scope,rev,f("terminal"),++t,true,proof);}
        void learn(String goal,String a,String label,String b,boolean proof){
            start(goal,a);must(offer(a)==null);must(accept(null,a,label));must(obs(b));must(named(b));must(publish(proof)==proof);
        }
        void full(String goal,String a,String label,String b){
            start(goal,a);LiteralPrefixMemory.Offer o=offer(a);must(o!=null&&label.equals(o.label()));
            must(claim(o,a));must(accept(o,a,label));must(obs(b));must(offer(b)==null);must(named(b));must(publish(true));
        }
        void missing(String goal,String a){start(goal,a);must(offer(a)==null);m.abort(s);}
        void available(String goal,String a,String label){
            start(goal,a);LiteralPrefixMemory.Offer o=offer(a);must(o!=null&&label.equals(o.label()));m.abort(s);
        }
        void both(){learn("same","home A","Menu","list A",true);learn("same","home B","Bibliotheek","list B",true);}
    }
    public static void main(String[] args){
        H h=new H(false);h.both();must(h.m.size()==1);h.missing("same","home A");h.available("same","home B","Bibliotheek");
        h=new H(true);h.both();must(h.m.size()==2);
        h.full("same","home A","Menu","list A");h.full("same","home B","Bibliotheek","list B");
        h.missing("other","home A");h.missing("same","home A changed");h.missing("same","list A");
        h.learn("same","home C","Collecties","list C",true);
        must(h.m.size()==2);h.missing("same","home A");h.available("same","home B","Bibliotheek");h.available("same","home C","Collecties");
        // Failed alternative proof cannot replace another verified route.
        h=new H(true);h.learn("same","home A","Menu","list A",true);h.learn("same","home B","Bibliotheek","list B",false);
        must(h.m.size()==1);h.available("same","home A","Menu");h.missing("same","home B");
        // Actual divergence invalidates only the selected entry, not a separately verified path.
        h=new H(true);h.both();h.start("same","home A");LiteralPrefixMemory.Offer o=h.offer("home A");
        must(h.claim(o,"home A"));must(h.accept(o,"home A","Menu"));must(!h.obs("wrong"));
        must(h.m.size()==1);h.missing("same","home A");h.available("same","home B","Bibliotheek");
        h.learn("same","home A","Overzicht","new list A",true);must(h.m.size()==2);h.available("same","home A","Overzicht");
        // STOP consumes outstanding proposals; separately verified entries survive without TTL renewal.
        h.start("same","home A");o=h.offer("home A");h.m.abort(h.s);must(!h.claim(o,"home A"));must(!h.publish(true));
        must(h.m.size()==2);h.available("same","home A","Overzicht");h.available("same","home B","Bibliotheek");
        // Same start/goal mapping from a different goal remains distinct.
        h.learn("other","home A","Menu","other list",true);must(h.m.size()==3);
        h.available("other","home A","Menu");h.available("same","home A","Overzicht");
        // Independent TTL: verifying B cannot keep A alive.
        h=new H(true);h.learn("same","home A","Menu","list A",true);long aTime=h.t;h.t+=1000;
        h.learn("same","home B","Bibliotheek","list B",true);h.t=aTime+LiteralPrefixMemory.TTL_MS;
        h.missing("same","home A");must(h.m.size()==1);h.available("same","home B","Bibliotheek");
        // Overflow never expands the original eight total entry bound.
        h=new H(true);for(int i=0;i<5;i++){
            h.learn("goal"+i,"home A","Menu","list A",true);h.learn("goal"+i,"home B","Bibliotheek","list B",true);
            must(h.m.size()<=LiteralPrefixMemory.CAP);
        }
        must(h.m.size()==LiteralPrefixMemory.CAP);h.missing("goal0","home A");h.missing("goal0","home B");
        h.available("goal4","home A","Menu");h.available("goal4","home B","Bibliotheek");
        // Global policy change, scope change, revocation and rollback clear all alternatives.
        for(int mode=0;mode<4;mode++){
            H q=new H(true);q.both();
            if(mode==0){q.rev++;q.start("same","home A");must(q.offer("home A")==null);}
            if(mode==1)must(q.m.begin(new Object(),q.rev,new Object(),"same",++q.t,true)!=null);
            if(mode==2)q.m.revoke();
            if(mode==3)must(q.m.begin(q.scope,q.rev,new Object(),"same",q.t-1,true)==null);
            must(q.m.size()==0);
        }
        // Every old claim guard independently applies to the second route.
        for(int mask=0;mask<512;mask++){
            H q=new H(true);q.both();q.start("same","home B");o=q.offer("home B");
            must(o!=null&&"Bibliotheek".equals(o.label()));
            LiteralPrefixMemory.Session s=q.s;
            if((mask&256)==0)q.m.abort(s);
            q.t+=(mask&8)!=0?10:LiteralPrefixMemory.OFFER_MS+1;
            must(q.m.claim((mask&128)!=0?s:null,(mask&1)!=0?q.owner:new Object(),
                (mask&2)!=0?q.scope:new Object(),(mask&4)!=0?q.rev:q.rev+1,
                (mask&32)!=0?o:null,q.f((mask&64)!=0?"home B":"home A"),q.t,(mask&16)!=0)==(mask==511));
        }
        System.out.println("alternative controls passed: "+checks);
    }
}
