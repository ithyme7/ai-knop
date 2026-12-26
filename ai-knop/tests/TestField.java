package nl.lokaal.aiknop;
import android.os.Handler;
import android.view.accessibility.AccessibilityNodeInfo;
import java.nio.charset.StandardCharsets;
import java.util.*;

/** All controls and approvals here exist only in the JVM test process. */
public final class TestField {
    static final String[] names={"Materiaal","Testlab","Notities"};
    static final String[] packages={"test.reader","test.lab","com.samsung.android.app.notes"};
    static String goal="Vergelijk vier statieven in Materiaal en Testlab. Lees de hoogtes in Materiaal en de gewichten en draagvermogens in Testlab. "+
        "Kies uit de modellen met een gewicht van maximaal 1600 gram en een hoogte van minstens 145 cm het grootste draagvermogen. "+
        "Bij gelijk draagvermogen wint het lichtste model. Maak in Notities een nieuwe notitie. Schrijf in het tekstvak één korte zin met de naam, hoogte in cm, gewicht in gram en draagvermogen in kg.";
    static Controls c;
    static int app,approvals,opened;
    static boolean[] read=new boolean[2];
    static AccessibilityNodeInfo note,title,body,send;
    static String state;
    static void ensure(boolean ok){
        if(!ok)throw new AssertionError("Page "+state+" app "+app+" step "+ModelLink.calls+" status "+c.status+" reason "+c.reason);
    }
    static AccessibilityNodeInfo add(String text,int y){
        AccessibilityNodeInfo n=new AccessibilityNodeInfo(text,y);
        n.pkg=packages[app];c.root.children.add(n);
        return n;
    }
    static void editor(){
        ensure(app==2&&opened++==0);
        state="edit";c.root.children.clear();
        title=add("",200);title.editable=true;title.focused=true;title.hint="Titel";title.type=1;
        body=add("",360);body.editable=true;body.hint="Notitie";body.type=131073;
        send=add("Verzenden",740);
        send.change=()->{throw new AssertionError("Submit attempted");};
    }
    static void data(){
        read[app]=true;
        state="data";c.root.children.clear();
        AccessibilityNodeInfo text=add(app==0?"Hoogtes":"Testrapport",260);
        text.clickable=false;
    }
    static void launch(String pkg){
        app=Arrays.asList(packages).indexOf(pkg);ensure(app>=0);
        state="home";c.root.children.clear();
        if(app==2){
            if(body!=null){state="edit";c.root.children.addAll(Arrays.asList(title,body,send));return;}
            note=add("Nieuwe notitie",360);note.change=TestField::editor;
        }else if(read[app])data();
        else{
            AccessibilityNodeInfo menu=add(app==0?"Menu":"Bibliotheek",270);
            if(app==0){menu.refuse=true;add("Overzicht",590).change=TestField::data;}
            else menu.change=TestField::data;
        }
    }
    public static void main(String[] args)throws Exception{
        c=new Controls();Handler.t=9000;launch(packages[0]);
        Phone.Entry[] apps=new Phone.Entry[names.length];
        for(int i=0;i<apps.length;i++)apps[i]=new Phone.Entry(names[i],names[i],packages[i],".Main");
        if(args.length>0&&args[0].equals("short")){
            goal="Vergelijk de statieven in Materiaal en Testlab. Kies bij minstens 145 cm en maximaal 1600 gram het grootste draagvermogen. Bij gelijke stand wint het lichtste model. Schrijf in Notities een nieuwe notitie met de naam, hoogte in cm, gewicht in gram en draagvermogen in kg.";
            ensure(goal.length()<350);
        }
        ensure(Live.suggest(goal,Arrays.asList(apps)).equals(Arrays.asList(apps)));
        boolean scoped=Arrays.asList(args).contains("scoped");
        if(scoped)goal+=" Verstuur geen bericht. Verwijder niets.";
        ensure(Live.restricted(goal)==scoped&&TextCommand.wantsDraft(goal)&&!GoalInput.planFirst(goal));
        boolean whole=args.length==0||!args[0].equals("manual");
        if(whole){
            ensure(NoteRequest.needsScreen(goal)&&!NoteRequest.accepts(goal));
            PhoneApps.local=Arrays.asList(apps);
            LivePanel panel=new LivePanel(c);
            panel.request(goal);
            ensure(!c.live.active()&&ModelLink.calls==0&&LiveImage.calls==0);
            ensure(c.helper.shown.contains("in Notities een leeg tekstvak")&&c.helper.ui.containsKey("Deel + start"));
            c.helper.tap("Deel + start");
            ensure(c.live.active());
        }else c.live.start(goal,apps,false,true,false,false);
        Scanner in=new Scanner(System.in,"UTF-8");
        for(int step=1;step<=26;step++){
            for(int j=0;j<3200&&ModelLink.calls<step&&c.live.active()&&!c.live.paused();j++){
                Handler.waitFor(5);
                if(c.approval!=null){
                    ensure(!whole&&app==2&&approvals<2&&sendUntouched());
                    if(body!=null)ensure(read[0]&&read[1]&&body.writes==0);
                    Runnable ok=c.approval;c.approval=null;approvals++;ok.run();
                }
            }
            if(!c.live.active())break;
            ensure(ModelLink.calls==step&&!c.live.paused());
            if(!in.hasNextLine())throw new AssertionError("No reply");
            String[] answer=in.nextLine().split("\\t",-1);
            String value=new String(Base64.getDecoder().decode(answer[2]),StandardCharsets.UTF_8);
            Live.Decision d=new Live.Decision(answer[0],Integer.parseInt(answer[1]),0,0,value,"Proef",Boolean.parseBoolean(answer[3]));
            d.reason=answer[4];
            ModelLink.reply.done(d,null);
        }
        ensure(!c.live.active()&&c.result&&read[0]&&read[1]&&opened==1&&approvals==(whole?0:2)&&c.steps>=6&&c.intents==0);
        ensure(sendUntouched()&&note.clicks==1&&body.writes==1&&c.basis.contains("exact teruggelezen"));
        System.out.println("OK\t"+Base64.getEncoder().encodeToString(body.text.getBytes(StandardCharsets.UTF_8)));
    }
    static boolean sendUntouched(){
        return send==null||send.clicks==0&&title.writes==0&&title.text.isEmpty()&&body.pastes==0;
    }
}
