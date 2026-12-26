package nl.lokaal.aiknop;

import android.os.Handler;
import android.view.accessibility.AccessibilityNodeInfo;
import java.util.*;

/** The same menu logic, LiveScreen, LiveAgent and model link protocol as in
 * the Android exercise. The clock and accessibility nodes are synthetic. */
public class TestDetour {
    static Controls c;
    static Detour exercise;
    static void draw(){
        c.root.children.clear();
        int y=340;
        for(String label:exercise.choices()){
            AccessibilityNodeInfo n=new AccessibilityNodeInfo(label,y);
            n.pkg=c.root.pkg;n.change=()->{
                if(!exercise.accepts(label))throw new AssertionError("Invalid choice");
                int old=exercise.page();
                exercise.choose(label);
                if(exercise.page()!=old)draw();
            };
            c.root.children.add(n);y+=200;
        }
    }
    public static void main(String[] args){
        exercise=new Detour(Integer.parseInt(args[0]));
        Handler.t=10000;c=new Controls();
        c.root.pkg=c.targetPackage=c.getPackageName();
        draw();
        Phone.Entry app=new Phone.Entry("Oefenscherm","Oefenscherm",c.root.pkg,".LiveLab");
        c.live.start(Live.DETOUR_GOAL,new Phone.Entry[]{app},false,false,false,true);
        Scanner in=new Scanner(System.in,"UTF-8");
        for(int i=1;i<=5;i++){
            for(int j=0;j<90&&ModelLink.calls<i&&c.live.active()&&!c.live.paused();j++)Handler.waitFor(100);
            if(!c.live.active())break;
            if(ModelLink.calls!=i||c.approval!=null)throw new AssertionError("No verifiable turn "+i);
            String[] answer=in.nextLine().split("\\t",-1);
            ModelLink.reply.done(new Live.Decision(answer[0],Integer.parseInt(answer[1]),0,0,answer[2],"Stap"),null);
        }
        if(!c.result||c.steps!=3||c.live.active()||exercise.page()!=2||c.launches!=0||c.intents!=0||
            !"omweg-gelukt".equals(ModelLink.status))throw new AssertionError("Incomplete detour");
        System.out.println("OK");
    }
}
