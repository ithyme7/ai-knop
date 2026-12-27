package nl.lokaal.aiknop;
final class LiteralPrefixPreflightRecheckTest {
    private static int checks;
    private static void must(boolean v){checks++;if(!v)throw new AssertionError("prefix preflight recheck control "+checks);}
    private static final class H{
        final LiteralPrefixMemory m=new LiteralPrefixMemory();
        final Object scope=new Object();
        Object owner=new Object();
        LiteralPrefixMemory.Session s;
        long t=1000;
        LiteralPrefixMemory.Fingerprint scene(String x){return m.scene(x);}
        void begin(){
            owner=new Object();s=m.begin(scope,1,owner,"one",++t,true);must(s!=null);
            must(m.observe(s,owner,scope,1,scene("home"),++t,true));
        }
        H(){
            begin();
            must(m.accepted(s,owner,scope,1,null,scene("home"),"Menu",++t,true));
            must(m.observe(s,owner,scope,1,scene("menu"),++t,true));
            must(m.namedAccepted(s,owner,scope,1,scene("menu"),++t,true));
            must(m.publish(s,owner,scope,1,scene("terminal"),++t,true,true));
            begin();
        }
        LiteralPrefixMemory.Offer offer(){
            LiteralPrefixMemory.Offer o=m.propose(s,owner,scope,1,scene("home"),++t,true);must(o!=null);return o;
        }
        boolean check(LiteralPrefixMemory.Offer o,long now){
            return m.canRecheck(s,owner,scope,1,o,scene("home"),now,true);
        }
        boolean claim(LiteralPrefixMemory.Offer o,long now){return m.claim(s,owner,scope,1,o,scene("home"),now,true);}
    }
    public static void main(String[] args){
        for(int mask=0;mask<1024;mask++){
            H h=new H();LiteralPrefixMemory.Offer o=h.offer();
            boolean sameS=(mask&1)!=0,sameOwner=(mask&2)!=0,sameScope=(mask&4)!=0,sameRev=(mask&8)!=0,
                fresh=(mask&16)!=0,eligible=(mask&32)!=0,sameOffer=(mask&64)!=0,sameScene=(mask&128)!=0,
                unclaimed=(mask&256)!=0,active=(mask&512)!=0;
            if(!unclaimed)must(h.claim(o,h.t));
            if(!active)h.m.abort(h.s);
            long now=h.t+(fresh?10:LiteralPrefixMemory.OFFER_MS+1);
            boolean valid=h.m.canRecheck(sameS?h.s:null,sameOwner?h.owner:new Object(),sameScope?h.scope:new Object(),
                sameRev?1:2,sameOffer?o:null,h.scene(sameScene?"home":"different"),now,eligible);
            must(valid==(mask==1023));
            if(valid){
                // The check itself neither claims nor consumes nor extends.
                must(h.claim(o,now));must(!h.check(o,now));must(h.m.accepted(h.s,h.owner,h.scope,1,o,h.scene("home"),"Menu",now,true));
            }
        }
        // Every possible age, including the exact original deadline. A
        // repeated positive check never creates a new 250ms window.
        for(int i=0;i<=251;i++){
            H h=new H();LiteralPrefixMemory.Offer o=h.offer();long issued=h.t;
            must(h.check(o,issued));must(h.check(o,issued+i)==(i<=250));
            must(h.claim(o,issued+i)==(i<=250));
        }
        H h=new H();LiteralPrefixMemory.Offer o=h.offer();long issued=h.t;
        for(int i=0;i<=250;i++)must(h.check(o,issued+i));
        must(!h.check(o,issued+251));must(!h.claim(o,issued+251));
        h=new H();o=h.offer();must(h.check(o,h.t));h.m.revoke();must(!h.check(o,h.t));must(!h.claim(o,h.t));
        h=new H();o=h.offer();must(!h.m.canRecheck(h.s,h.owner,h.scope,1,o,new LiteralPrefixMemory().scene("home"),h.t,true));
        must(h.check(o,h.t));must(h.claim(o,h.t));must(!h.check(o,h.t));
        h=new H();o=h.offer();must(!h.check(o,h.t-1));must(!h.claim(o,h.t));
        System.out.println("Literal prefix preflight recheck controls: "+checks);
    }
}
