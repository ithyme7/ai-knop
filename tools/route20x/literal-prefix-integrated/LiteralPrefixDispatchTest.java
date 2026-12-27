package nl.lokaal.aiknop;

import java.util.Collections;
final class LiteralPrefixDispatchTest {
    private static int checks;
    private static void must(boolean v){checks++;if(!v)throw new AssertionError("prefix dispatch control "+checks);}
    public static void main(String[] args){
        String goal="Open ‘Onderwerpen 123-2’ in Routeproef Atlas.";
        for(int mask=0;mask<512;mask++){
            boolean local=(mask&1)==0,review=(mask&2)!=0,watch=(mask&4)!=0,vision=(mask&8)!=0,
                verified=(mask&16)!=0,browse=(mask&32)!=0,extra=(mask&64)!=0,wrongType=(mask&128)!=0,
                wrongLabel=(mask&256)!=0;
            Live.Decision d=new Live.Decision("choose",1,0,0,extra?"extra":"","Ik controleer de route.",local,review,true);
            d.browse=browse;d.verified=verified;
            Live.Choice h=new Live.Choice(wrongType?"named":"nav",wrongLabel?"Afspelen":"Menu","a");
            must(d.allowed(goal,Collections.singletonList(h),watch,vision)==(mask==0));
        }
        for(String label:new String[]{"Zoeken","Dossiers","Instellingen","Afspelen","Menu ","menu","Verwijderen"}){
            must(!LiteralPrefixMemory.structural(label));
            must(!new Live.Decision("choose",1,0,0,"","Ik controleer de route.",true,false,true).allowed(goal,
                Collections.singletonList(new Live.Choice("nav",label,"b")),false,false));
        }
        for(String action:new String[]{"done","wait","ask","inspect","point","watch"})
            must(!new Live.Decision(action,0,0,0,"","Ik controleer de route.",true,false,true)
                .allowed(goal,Collections.emptyList(),false,false));
        must(!new Live.Decision("choose",1,0,0,"","Ik controleer.").literalPrefix);
        must(!new Live.Decision("choose",1,0,0,"","Ik controleer.",true).literalPrefix);
        must(!new Live.Decision("choose",1,0,0,"","Ik controleer.",true,true).literalPrefix);
        must(new Live.Decision("choose",1,0,0,"","Ik controleer.").allowed(goal,
            Collections.singletonList(new Live.Choice("nav","Menu","b")),false,false));
        // Explicit rejection removes a previously verified replay, while STOP
        // abort only abandons the current unverified session.
        LiteralPrefixMemory m=new LiteralPrefixMemory();Object scope=new Object(),owner=new Object();
        LiteralPrefixMemory.Fingerprint home=m.scene("home"),next=m.scene("next"),terminal=m.scene("terminal");
        LiteralPrefixMemory.Session s=m.begin(scope,1,owner,goal,1,true);
        must(m.observe(s,owner,scope,1,home,2,true));
        must(m.accepted(s,owner,scope,1,null,home,"Menu",3,true));
        must(m.observe(s,owner,scope,1,next,4,true));
        must(m.namedAccepted(s,owner,scope,1,next,5,true));
        must(m.publish(s,owner,scope,1,terminal,6,true,true));must(m.size()==1);
        s=m.begin(scope,1,owner,goal,7,true);
        must(m.observe(s,owner,scope,1,home,8,true));must(m.propose(s,owner,scope,1,home,9,true)!=null);
        m.abort(s);must(m.size()==1);
        s=m.begin(scope,1,owner,goal,10,true);must(m.observe(s,owner,scope,1,home,11,true));
        must(m.propose(s,owner,scope,1,home,12,true)!=null);
        m.reject(s);must(m.size()==0);
        System.out.println("Literal prefix dispatch controls: "+checks);
    }
}
