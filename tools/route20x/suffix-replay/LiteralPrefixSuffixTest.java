package nl.lokaal.aiknop;

final class LiteralPrefixSuffixTest {
    static int checks;
    static void must(boolean v){if(!v)throw new AssertionError("suffix control "+(++checks));checks++;}
    static class H{
        final LiteralPrefixMemory m;
        Object scope=new Object(),owner;
        long t=1000,revision=1,learned;
        LiteralPrefixMemory.Session s;
        H(boolean enabled){m=new LiteralPrefixMemory(enabled);}
        void begin(String goal){owner=new Object();s=m.begin(scope,revision,owner,goal,++t,true);must(s!=null);}
        LiteralPrefixMemory.Fingerprint f(String scene){return m.scene(scene);}
        boolean obs(String a){return m.observe(s,owner,scope,revision,f(a),++t,true);}
        LiteralPrefixMemory.Offer offer(String a){return m.propose(s,owner,scope,revision,f(a),++t,true);}
        boolean claim(LiteralPrefixMemory.Offer o,String a){return m.claim(s,owner,scope,revision,o,f(a),++t,true);}
        boolean accept(LiteralPrefixMemory.Offer o,String a,String label){return m.accepted(s,owner,scope,revision,o,f(a),label,++t,true);}
        boolean named(String a){return m.namedAccepted(s,owner,scope,revision,f(a),++t,true);}
        boolean publish(boolean proof){return m.publish(s,owner,scope,revision,f("done"),++t,true,proof);}
        void train(){
            begin("exact goal");must(obs("home"));must(offer("home")==null);must(accept(null,"home","Menu"));
            must(obs("menu"));must(accept(null,"menu","Bibliotheek"));must(obs("library"));
            must(accept(null,"library","Collecties"));must(obs("list"));must(named("list"));must(publish(true));
            learned=t;must(m.size()==1);
        }
        void start(String goal,String a){begin(goal);must(obs(a));}
        void move(String a,String label,String b){
            LiteralPrefixMemory.Offer o=offer(a);must(o!=null&&label.equals(o.label()));must(claim(o,a));must(accept(o,a,label));must(obs(b));
        }
        void suffix(){
            start("exact goal","menu");move("menu","Bibliotheek","library");move("library","Collecties","list");
            must(offer("list")==null);must(named("list"));must(publish(true));
        }
    }
    public static void main(String[] args){
        H h=new H(false);h.train();h.start("exact goal","menu");must(h.offer("menu")==null);
        h=new H(true);h.train();h.suffix();must(h.m.size()==1);
        h.start("exact goal","home");h.move("home","Menu","menu");h.move("menu","Bibliotheek","library");h.move("library","Collecties","list");
        must(h.named("list"));must(h.publish(true));
        h=new H(true);h.train();h.start("exact goal","library");h.move("library","Collecties","list");must(h.named("list"));must(h.publish(true));
        h=new H(true);h.train();h.t=h.learned+LiteralPrefixMemory.TTL_MS-100;h.suffix();
        h.t=h.learned+LiteralPrefixMemory.TTL_MS;h.start("exact goal","home");must(h.offer("home")==null);must(h.m.size()==0);
        h=new H(true);h.train();h.start("different goal","menu");must(h.offer("menu")==null);h.m.abort(h.s);
        h.start("exact goal","menu changed");must(h.offer("menu changed")==null);h.m.abort(h.s);
        h.start("exact goal","list");must(h.offer("list")==null);h.m.abort(h.s);
        h.start("exact goal","menu");LiteralPrefixMemory.Offer o=h.offer("menu");must(o!=null);h.m.abort(h.s);must(!h.claim(o,"menu"));must(!h.publish(true));must(h.m.size()==1);
        h.start("exact goal","menu");must(!h.named("menu"));must(h.m.size()==0);
        h=new H(true);h.train();h.start("exact goal","menu");o=h.offer("menu");must(h.claim(o,"menu"));must(h.accept(o,"menu","Bibliotheek"));must(!h.obs("home"));must(h.m.size()==0);
        h=new H(true);h.train();h.start("exact goal","menu");h.move("menu","Bibliotheek","library");h.move("library","Collecties","list");must(!h.publish(true));must(h.m.size()==0);
        h=new H(true);h.train();h.start("exact goal","menu");h.move("menu","Bibliotheek","library");h.move("library","Collecties","list");must(h.named("list"));must(!h.publish(false));must(h.m.size()==0);
        // Same 9 independent guard dimensions as full-prefix replay. Only all-good may claim.
        for(int mask=0;mask<512;mask++){
            H q=new H(true);q.train();q.start("exact goal","menu");o=q.offer("menu");
            must(o!=null&&"Bibliotheek".equals(o.label()));
            LiteralPrefixMemory.Session s=q.s;
            if((mask&256)==0)q.m.abort(s);
            q.t+=(mask&8)!=0?10:LiteralPrefixMemory.OFFER_MS+1;
            must(q.m.claim((mask&128)!=0?s:null,(mask&1)!=0?q.owner:new Object(),
                (mask&2)!=0?q.scope:new Object(),(mask&4)!=0?q.revision:q.revision+1,
                (mask&32)!=0?o:null,q.f((mask&64)!=0?"menu":"wrong"),q.t,(mask&16)!=0)==(mask==511));
        }
        System.out.println("suffix controls passed: "+checks);
    }
}
