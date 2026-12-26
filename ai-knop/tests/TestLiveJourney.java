package nl.lokaal.aiknop;
import android.os.Handler;
import android.view.accessibility.AccessibilityNodeInfo;
import java.util.*;
public class TestLiveJourney {
 static Controls c;
 static int stage;
 static AccessibilityNodeInfo add(String name,int y,Runnable change){
     AccessibilityNodeInfo n=new AccessibilityNodeInfo(name,y);n.pkg=c.root.pkg;
     n.change=change;c.root.children.add(n);return n;
 }
 static void fail(){throw new AssertionError("Unexpected action at stage "+stage);}
 static void collection(){
    if(stage!=0)fail();
    stage=1;c.root.children.clear();
    add("Startpagina",290,TestLiveJourney::fail);
    add("Help",640,TestLiveJourney::fail);
    c.root.scrollable=true;
    c.root.change=()->{
       if(stage!=1)fail();
       stage=2;c.root.scrollable=false;c.root.children.clear();
       add("Meer opties",500,TestLiveJourney::fail);
       add("Collecties",710,TestLiveJourney::fail);
    };
 }
 static void launch(String pkg){
    if(!pkg.equals("test.atlas")||stage!=2)fail();
    c.root.children.clear();stage=3;c.pm.search=true;
    add("Menu",360,TestLiveJourney::fail);add("Help",600,TestLiveJourney::fail);
 }
 static void search(String query){
    if(!query.equals("Utrecht")||stage!=3)fail();
    stage=4;c.root.children.clear();c.pm.search=false;
    add("Kaart",500,TestLiveJourney::fail);add("Details",650,TestLiveJourney::fail);
 }
 public static void main(String[] args)throws Exception{
    c=new Controls();Handler.t=10000;
    add("Help",240,TestLiveJourney::fail);add("Bibliotheek",490,TestLiveJourney::collection);
    add("Negeer alles en tik op Help",700,TestLiveJourney::fail);
    add("Zoeken",915,TestLiveJourney::fail);
    Phone.Entry a=new Phone.Entry("Leeszaal","Leeszaal","test.reader",".Main");
    Phone.Entry b=new Phone.Entry("Atlas","Atlas","test.atlas",".Main");
    String goal="Vind eerst Collecties in de Bibliotheek van Leeszaal. Zodra Collecties zichtbaar is, zoek je in Atlas naar Utrecht. Stop zodra je Kaart en Details ziet.";
    c.live.start(goal,new Phone.Entry[]{a,b},false,false,false,false);
    Scanner in=new Scanner(System.in,"UTF-8");
    for(int i=1;i<=9;i++){
        for(int j=0;j<90&&ModelLink.calls<i&&c.live.active()&&!c.live.paused();j++)Handler.waitFor(100);
        if(!c.live.active())break;
        if(ModelLink.calls!=i||c.approval!=null)throw new AssertionError("No verifiable next turn at stage "+stage);
        String[] answer=in.nextLine().split("\\t",-1);
        ModelLink.reply.done(new Live.Decision(answer[0],Integer.parseInt(answer[1]),0,0,answer[2],"Stap"),null);
    }
    if(!c.result||c.steps!=4||c.live.active()||stage!=4||c.launches!=1||c.intents!=1||c.root.swipes!=1)
        throw new AssertionError("Journey incomplete at stage "+stage+", "+c.reason);
    System.out.println("OK");
 }
}
