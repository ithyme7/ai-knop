package nl.lokaal.aiknop;

final class LiteralCanonicalDestinationTest {
    private static final String APP="Routeproef Atlas",TITLE="Collectie 244-1";
    private static final String[] VERBS={"Open ","Vind en open "};
    private static final String[][] QUOTES={{"‘","’"},{"\"","\""},{"'","'"}};
    private static int checks=0;
    private static void must(boolean v){checks++;if(!v)throw new AssertionError("control "+checks);}
    private static String key(String command,String app,String title){return LiteralNamedReview.routeKey(command,app,title);}
    private static String cmd(int verb,int quote,String app,String title){return VERBS[verb]+QUOTES[quote][0]+title+QUOTES[quote][1]+" in "+app+".";}
    private static final class Study {
        final Object scope=new Object();
        Object owner;
        final LiteralPrefixMemory memory=new LiteralPrefixMemory();
        LiteralPrefixMemory.Session session;
        long now=1000,rev=1;
        void begin(String k){owner=new Object();session=memory.begin(scope,rev,owner,k,++now,true);must(session!=null);}
        LiteralPrefixMemory.Fingerprint scene(String t){return memory.scene(t);}
        boolean obs(String t){return memory.observe(session,owner,scope,rev,scene(t),++now,true);}
        LiteralPrefixMemory.Offer propose(String t){return memory.propose(session,owner,scope,rev,scene(t),++now,true);}
        boolean claim(LiteralPrefixMemory.Offer o,String t){return memory.claim(session,owner,scope,rev,o,scene(t),++now,true);}
        boolean action(LiteralPrefixMemory.Offer o,String t){return memory.accepted(session,owner,scope,rev,o,scene(t),"Menu",++now,true);}
        void train(String k){
            begin(k);must(obs("home"));must(propose("home")==null);must(action(null,"home"));must(obs("menu"));
            must(memory.namedAccepted(session,owner,scope,rev,scene("menu"),++now,true));
            must(memory.publish(session,owner,scope,rev,scene("goal"),++now,true,true));
        }
    }
    public static void main(String[] args){
        String original=key(cmd(0,0,APP,TITLE),APP,TITLE);must(original!=null);
        for(int v=0;v<2;v++)for(int q=0;q<3;q++){
            String cold=key(cmd(v,q,APP,TITLE),APP,TITLE);must(original.equals(cold));
            for(int w=0;w<2;w++)for(int r=0;r<3;r++){
                String warm=key(cmd(w,r,APP,TITLE),APP,TITLE);must(cold.equals(warm));
                Study s=new Study();s.train(cold);s.begin(warm);must(s.obs("home"));
                LiteralPrefixMemory.Offer o=s.propose("home");must(o!=null&&"Menu".equals(o.label()));
                must(s.claim(o,"home"));must(s.action(o,"home"));must(s.obs("menu"));
                must(s.propose("menu")==null);
                // No retained named permission or publication absent fresh terminal proof.
                must(!s.memory.publish(s.session,s.owner,s.scope,s.rev,s.scene("goal"),++s.now,true,true));
            }
        }
        String otherTitle="Collectie 245-2",otherApp="Routeproef Kompas";
        String t=key(cmd(0,0,APP,otherTitle),APP,otherTitle),a=key(cmd(0,0,otherApp,TITLE),otherApp,TITLE);
        must(t!=null&&!original.equals(t));must(a!=null&&!original.equals(a));must(!a.equals(t));
        for(String k:new String[]{t,a}){
            Study s=new Study();s.train(original);s.begin(k);must(s.obs("home"));must(s.propose("home")==null);
        }
        String g=cmd(0,0,APP,TITLE);
        for(String x:new String[]{null,g+" ",g+" En daarna iets anders.","Open niet ‘"+TITLE+"’ in "+APP+".",
                "Open "+TITLE+" in "+APP+".","Open ‘"+TITLE+"’ in "+APP+" en klik verder.",
                "Open ‘"+TITLE+"’ in "+APP+" zonder bevestiging.","Open ‘"+TITLE+"’ in "+APP}){
            must(key(x,APP,TITLE)==null);
        }
        for(String wrong:new String[]{null,otherTitle,TITLE+" ",TITLE.toLowerCase(java.util.Locale.ROOT)})must(key(g,APP,wrong)==null);
        for(String wrong:new String[]{null,otherApp,APP+" ",APP.toLowerCase(java.util.Locale.ROOT)})must(key(g,wrong,TITLE)==null);
        Study s=new Study();s.train(original);s.begin(key(cmd(1,0,APP,TITLE),APP,TITLE));
        must(s.obs("different screen"));must(s.propose("different screen")==null);
        s.begin(original);must(s.obs("home"));LiteralPrefixMemory.Offer o=s.propose("home");must(o!=null);
        s.memory.abort(s.session);must(!s.claim(o,"home"));
        s.rev++;s.begin(original);must(s.obs("home"));must(s.propose("home")==null);
        System.out.println("canonical destination controls "+checks);
    }
}
