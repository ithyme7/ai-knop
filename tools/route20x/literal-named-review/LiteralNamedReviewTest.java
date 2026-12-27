package nl.lokaal.aiknop;
import java.util.*;

public final class LiteralNamedReviewTest {
    private static final Object OWNER=new Object(),REQUEST=new Object(),DECISION=new Object(),HIT=new Object(),OTHER=new Object();
    private static final String APP="Routeproef Atlas",TITLE="Bibliotheek 243-0",GOAL="Open ‘"+TITLE+"’ in "+APP+".";
    private static int checks;
    private static void check(boolean actual,boolean expected,String name){
        checks++;if(actual!=expected)throw new AssertionError(name);
    }
    private static LiteralNamedReview.Ticket ticket(){
        return new LiteralNamedReview.Ticket(OWNER,REQUEST,DECISION,HIT,7,9,11,13,15,17);
    }
    private static Live.Decision decision(boolean local,boolean literal,String action,String value){
        return new Live.Decision(action,"choose".equals(action)?1:0,0,0,value,"Ik controleer de knop.",local,literal);
    }
    public static void main(String[] args){
        for(int i=0;i<2048;i++){
            LiteralNamedReview.Ticket t=ticket();
            check(t.take((i&1)==0?OWNER:OTHER,(i&2)==0?REQUEST:OTHER,(i&4)==0?DECISION:OTHER,
                (i&8)==0?HIT:OTHER,(i&16)==0?7:8,(i&32)==0?9:10,(i&64)==0?11:12,
                (i&128)==0?13:14,(i&256)==0?15:16,(i&512)==0?17:18,(i&1024)==0),i==0,"ticket identity "+i);
            check(t.take(OWNER,REQUEST,DECISION,HIT,7,9,11,13,15,17,true),false,"one shot "+i);
        }
        check(new LiteralNamedReview.Ticket(null,REQUEST,DECISION,HIT,7,9,11,13,15,17)
            .take(null,REQUEST,DECISION,HIT,7,9,11,13,15,17,true),false,"null owner");
        check(new LiteralNamedReview.Ticket(OWNER,REQUEST,DECISION,HIT,-1,9,11,13,15,17)
            .take(OWNER,REQUEST,DECISION,HIT,-1,9,11,13,15,17,true),false,"missing STOP");
        check(LiteralNamedReview.goal(GOAL,TITLE),true,"exact original grammar");
        check(LiteralNamedReview.goal("Vind en open \""+TITLE+"\" in "+APP+".",TITLE),true,"exact search and open");
        for(String g:new String[]{null,"Open "+TITLE+" in "+APP+".","Open ‘"+TITLE+"’ in "+APP+"",
            GOAL+" Open nog iets.","Open ‘"+TITLE+"’ in "+APP+" en open nog iets.","Open ‘"+TITLE+"’ in "+APP+" daarna nog iets.","Open niet ‘"+TITLE+"’ in "+APP+".","Open ‘"+TITLE+"’ in "+APP+". ","Open ‘"+TITLE+"’."})
            check(LiteralNamedReview.goal(g,TITLE),false,"ambiguous goal "+g);
        for(String l:new String[]{null,TITLE.toLowerCase(Locale.ROOT),TITLE+" ",TITLE+" archief","Andere pagina"})
            check(LiteralNamedReview.goal(GOAL,l),false,"nonexact label "+l);
        List<Live.Choice> named=Collections.singletonList(new Live.Choice("named",TITLE,"a"));
        for(int m=0;m<64;m++){
            Live.Decision d=decision((m&1)==0,true,"choose",(m&32)==0?"":"extra");
            d.browse=(m&8)!=0;d.verified=(m&16)!=0;
            check(d.allowed(GOAL,named,(m&2)!=0,(m&4)!=0),m==0,"internal marker guard "+m);
        }
        for(String action:new String[]{"done","wait","ask","inspect","point","watch"})
            check(decision(true,true,action,"").allowed(GOAL,named,false,false),false,"marker cannot "+action);
        check(decision(true,true,"choose","").allowed(GOAL,Collections.singletonList(new Live.Choice("named","Andere pagina","b")),false,false),false,"wrong named");
        check(decision(true,true,"choose","").allowed(GOAL,Collections.singletonList(new Live.Choice("nav","Menu","b")),false,false),false,"wrong type");
        check(!new Live.Decision("choose",1,0,0,"","Ik controleer.").literalReview,true,"wire default");
        check(!decision(true,false,"choose","").literalReview,true,"original local default");
        check(decision(false,false,"choose","").allowed(GOAL,named,false,false),true,"ordinary model choice preserved");
        LiteralDestination.Request q=LiteralDestination.parse(GOAL,APP);
        for(int m=0;m<32;m++){
            LiteralDestination.Frame<Object> frame=new LiteralDestination.Frame<>(q);
            if((m&1)!=0)frame.invalidate();
            frame.see((m&2)==0?TITLE:TITLE+" ",(m&4)==0?null:"Andere knop",(m&8)==0,HIT);
            if((m&16)!=0)frame.see(TITLE,null,true,OTHER);
            check(frame.proof()==HIT,m==0,"whole frame unique exact "+m);
        }
        System.out.println("Literal named review controls: "+checks);
    }
}
