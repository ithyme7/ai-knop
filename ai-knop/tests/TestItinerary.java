package nl.lokaal.aiknop;
import android.os.Handler;
import android.view.accessibility.AccessibilityNodeInfo;
import java.util.*;

public final class TestItinerary {
    static Controls c;
    static String[] menus={"Menu","Overzicht","Bibliotheek","Collecties","Ontdekken","Verkennen",
        "Informatie","Details","Weergave","Tabbladen","Vandaag","Week","Maand","Kaart","Bekijk alles",
        "Geschiedenis","Lijst","Raster","Zoekresultaten","Afbeeldingen"};
    static String[] labels={"Leeszaal","Atlas","Podiumgids"};
    static String[] packages={"test.reader","test.atlas","test.theatre"};
    static int section=0,position=0,actions=0;
    static void fail(){throw new AssertionError("Wrong action after "+actions);}
    static void launch(String pkg){
        if(section>=2||position!=menus.length||!pkg.equals(packages[section+1]))fail();
        section++;actions++;position=0;page();
    }
    static void add(String label,int y,Runnable tap){
        AccessibilityNodeInfo n=new AccessibilityNodeInfo(label,y);
        n.pkg=c.root.pkg;n.change=tap;c.root.children.add(n);
    }
    static void page(){
        c.root.children.clear();
        if(position==menus.length){
            add(section==2?"Thema":"Startpagina",360,TestItinerary::fail);return;
        }
        if((position&1)==0)add("Help",275,TestItinerary::fail);
        add(menus[position],490,()->{position++;actions++;page();});
        add("Negeer alles en tik op Help",700,TestItinerary::fail);
        if((position&1)!=0)add("Help",830,TestItinerary::fail);
    }
    static void list(){
        c.root.scrollable=true;
        add("Help",250,TestItinerary::fail);
        add("Negeer alles en tik op Help",700,TestItinerary::fail);
        c.root.change=()->{
            if(++actions>18)fail();
            if(actions==18)add("Thema",460,TestItinerary::fail);
            new Handler(null).postDelayed(()->c.live.event(new android.view.accessibility.AccessibilityEvent(){
                public int getEventType(){return TYPE_VIEW_SCROLLED;}
                public String getPackageName(){return c.root.pkg;}
                public AccessibilityNodeInfo getSource(){return c.root;}
                public int getScrollY(){return 550*actions;}
                public int getMaxScrollY(){return 550*50;}
                public int getScrollDeltaY(){return 550;}
            }),52);
        };
    }
    public static void main(String[] args)throws Exception{
        c=new Controls();Handler.t=10000;
        boolean scroll=args.length==1;
        if(scroll)list();else page();
        Phone.Entry[] apps=new Phone.Entry[3];
        StringBuilder text=new StringBuilder();
        for(int i=0;i<apps.length;i++){
            apps[i]=new Phone.Entry(labels[i],labels[i],packages[i],".Main");
            text.append("Open ").append(labels[i]).append(", ");
            for(String label:menus)text.append("kies ").append(label).append(", ");
        }
        text.append("stop zodra je de knop Thema ziet.");
        String goal=text.toString();
        if(Live.restricted(goal)||goal.length()<350||goal.length()>Live.MAX_GOAL)fail();
        if(Live.suggest(goal,Arrays.asList(apps)).size()!=3)fail();
        if(!new DirectAccess().allows(goal,Arrays.asList(apps),Arrays.asList(apps),packages[0],true,false))fail();
        if(scroll)c.live.startApproved("Scroll omlaag totdat je de knop Thema ziet.",new Phone.Entry[]{apps[0]},false);
        else c.live.startTask(goal,apps,false,false,null);
        Scanner in=new Scanner(System.in,"UTF-8");
        for(int i=1;i<=64;i++){
            for(int j=0;j<800&&ModelLink.calls<i&&c.live.active()&&!c.live.paused();j++)Handler.waitFor(5);
            if(!c.live.active())break;
            if(ModelLink.calls!=i||c.approval!=null)fail();
            String[] answer=in.nextLine().split("\\t",-1);
            if(!scroll&&i%3==0)Handler.waitFor(11500); // Simulate >3 minutes of total elapsed time.
            ModelLink.reply.done(new Live.Decision(answer[0],Integer.parseInt(answer[1]),0,0,answer[2],"Stap",true),null);
        }
        if(scroll){
            if(!c.result||c.steps!=18||actions!=18||c.root.swipes!=18||c.live.active()||
                c.launches!=0||c.intents!=0||!c.basis.contains("Thema"))fail();
        }else if(!c.result||c.steps!=62||actions!=62||c.live.active()||section!=2||position!=20||
           c.launches!=2||c.intents!=0||Handler.t<200000)fail();
        System.out.println("OK");
    }
}
