package nl.lokaal.aiknop;
import java.util.*;

public final class ClosedNavReviewTest {
    static int checks;
    static void check(boolean b){if(!b)throw new AssertionError("case "+checks);checks++;}
    static boolean bit(int n,int i){return (n&(1<<i))!=0;}
    public static void main(String[] args){
        String goal="Open ‘Dossier 503-23’ in Routeproef Atlas.";
        check(LiteralDestination.namedApp(goal)!=null);
        for(String label:new String[]{"Dossiers","Overige","Resultaten"}){
            check(ClosedNavReview.label(label));check(ClosedNavReview.exact(label,null).equals(label));
            check(ClosedNavReview.exact(label,"").equals(label));check(ClosedNavReview.exact(label,label).equals(label));
            check(ClosedNavReview.related(" "+label.toLowerCase(Locale.ROOT)+" ").equals(label));
            check(ClosedNavReview.exact(" "+label,"")==null);check(ClosedNavReview.exact(label.toUpperCase(Locale.ROOT),null)==null);
            check(ClosedNavReview.exact(label,label+" ander")==null);
            check(Live.standard(label)==null);check(Live.canShare(label));
            Live.Choice review=new Live.Choice("review",label,"id",true),ordinary=new Live.Choice("review",label,"id");
            check(review.manual());check(review.allowed(false,false));check(!review.allowed(true,false));
            check(!review.allowed(false,true));check(!review.same(ordinary));check(!ordinary.allowed(false,false));check(ordinary.allowed(false,true));
            List<Live.Choice> options=Collections.singletonList(review);
            for(int n=0;n<128;n++){
                boolean local=bit(n,0),verified=bit(n,1),browse=bit(n,2),watch=bit(n,3),vision=bit(n,4),badGoal=bit(n,5),value=bit(n,6);
                Live.Decision d=new Live.Decision("choose",1,0,0,value?"x":"","Open de knop.",local);
                d.verified=verified;d.browse=browse;
                check(d.allowed(badGoal?"Open een app.":goal,options,watch,vision)==(n==0));
            }
            Live.Run r=new Live.Run(goal,false,false,0,true);
            check(!r.reserve(r.tag(),0,"s",review));check(r.count()==0);
            check(!r.reserve(r.tag(),0,"s",review,false));check(r.count()==0);
            check(!r.reserve(r.tag(),0,"s",ordinary,false,true));check(r.count()==0);
            check(r.reserve(r.tag(),0,"s",review,false,true));check(r.count()==1);
            check(!r.reserve(r.tag(),0,"s",review,false,true));r.stop();
            check(!r.reserve(r.tag(),0,"new",review,false,true));
            Live.Run wrong=new Live.Run("Open Routeproef Atlas.",false,false,0,true),unassisted=new Live.Run(goal,false,false,0,false);
            check(!wrong.reserve(wrong.tag(),0,"s",review,false,true));
            check(!unassisted.reserve(unassisted.tag(),0,"s",review,false,true));
            Live.Run visual=new Live.Run(goal,false,true,0,true);
            check(visual.reserve(visual.tag(),0,"s",ordinary));check(visual.count()==1);
        }
        for(String bad:new String[]{"","Dossiers oud","wachtwoord","Resultaten 123","Overige opties","dossiers"," Dossiers","Dossiers\n",null}){
            check(!ClosedNavReview.label(bad));check(ClosedNavReview.exact(bad,null)==null);
            boolean reject=false;try{new Live.Choice("review",bad,"id",true);}catch(RuntimeException ex){reject=true;}check(reject);
        }
        boolean reject=false;try{new Live.Choice("nav","Dossiers","id",true);}catch(IllegalArgumentException ex){reject=true;}check(reject);
        for(int n=0;n<512;n++){
            boolean expected=(n&31)==31&&(n&224)==0&&(n&256)==256;
            check(ClosedNavReview.expose(bit(n,0),bit(n,1),bit(n,2),bit(n,3),bit(n,4),bit(n,5),bit(n,6),bit(n,7),bit(n,8))==expected);
        }
        Object r=new Object(),h=new Object(),d=new Object(),other=new Object();
        for(int n=0;n<64;n++){
            ClosedNavReview.Ticket ticket=new ClosedNavReview.Ticket(r,h,d,5,7);
            check(ticket.take(bit(n,0)?r:other,bit(n,1)?h:other,bit(n,2)?d:other,bit(n,3)?5:6,bit(n,4)?7:8,bit(n,5))==(n==63));
            check(!ticket.take(r,h,d,5,7,true));
        }
        check(!new ClosedNavReview.Ticket(null,h,d,5,7).take(null,h,d,5,7,true));
        check(!new ClosedNavReview.Ticket(r,null,d,5,7).take(r,null,d,5,7,true));
        check(!new ClosedNavReview.Ticket(r,h,null,5,7).take(r,h,null,5,7,true));
        check(!new ClosedNavReview.Ticket(r,h,d,-1,7).take(r,h,d,-1,7,true));
        check(!new ClosedNavReview.Ticket(r,h,d,5,0).take(r,h,d,5,0,true));
        System.out.println("Closed navigation review checks: "+checks);
    }
}
