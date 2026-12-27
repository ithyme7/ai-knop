package nl.lokaal.aiknop;
import java.util.*;
import java.util.concurrent.Future;
import java.util.function.Consumer;
import android.widget.*;
class PhoneApps {
    static Phone.Entry maps=new Phone.Entry("Maps","Maps","com.google.android.apps.maps","Main");
    static Phone.Entry notes=new Phone.Entry("Notities","Notities","com.samsung.android.app.notes","Main");
    static Phone.Entry chrome=new Phone.Entry("Chrome","Chrome","com.android.chrome","Main");
    static Future<?> available(Controls c,String pkg,Consumer<List<Phone.Entry>> cb){
        cb.accept(Arrays.asList(notes,maps,chrome));return null;
    }
    static Future<?> all(Controls c,Consumer<List<Phone.Entry>> cb){return available(c,null,cb);}
}
class ModelLink {
    static DirectAccess grants=new DirectAccess();
    static DirectAccess approvals(){return grants;}
    interface Callback {void done(LinkFrame.Result result,String error);}
    static Callback pending;
    static String sent;
    static int stops;
    static boolean live(){return true;}
    static boolean canAdvise(){return true;}
    static void stop(){stops++;}
    static void advise(String goal,Callback cb){pending=cb;sent=goal;}
    static void advise(String goal,boolean web,Callback cb){assert web;pending=cb;sent=goal;}
    static void returnWeb(String... terms){
        LinkFrame.Result result=new LinkFrame.Result("Plan",Collections.emptyList(),false);
        result.publicQueries=Arrays.asList(terms);
        pending.done(result,null);
    }
    static void returnPlan(String... names){pending.done(new LinkFrame.Result("Kijk naar de opties.",Arrays.asList(names),true),null);}
}
class LiveScreen {static boolean searchable(Controls c,String pkg,String q){return true;}}
class LiveImage {static boolean available(Controls c){return true;}}
class Controls {
    static final int CARD=7,PICK_APPS=13,MINT=1,VERIFY=6;
    boolean enabled=true;
    boolean all;
    boolean automatic,inspect;
    boolean autoImage(){return allApps()&&automatic;}
    boolean allApps(){return enabled&&all;}
    Runnable armed;
    boolean direct(){return enabled;}
    void preparing(String label){layout(VERIFY);}
    void armDirect(String label,Runnable cb){armed=cb;}
    void direct(String goal,Phone.Entry app,LiveFast local){runs++;started=goal;approved=new Phone.Entry[]{app};}
    void startApproved(String goal,Phone.Entry[] apps,boolean read){start(goal,apps,false,false,read,false,null,null);}
    void startApproved(String goal,Phone.Entry[] apps,boolean read,boolean auto){inspect=auto;startApproved(goal,apps,read);}
    int routes;
    void startNavigation(String goal,Phone.Entry[] apps,boolean read){
        routes++;start(goal,apps,false,true,read,false,null,null);
    }
    int grants;
    BrowserSearch.Plan webPlan;
    boolean withoutImageButton;
    void startTask(String goal,Phone.Entry[] apps,boolean image,boolean audio,Live.Prior earlier,BrowserSearch.Plan web,boolean explicitNoImage){
        startTask(goal,apps,image,audio,earlier);webPlan=web;withoutImageButton=explicitNoImage;
    }
    void startTask(String goal,Phone.Entry[] apps,boolean image,boolean audio,Live.Prior earlier){
        grants++;start(goal,apps,false,image,audio,false,null,earlier);
    }
    int mode,runs;boolean closing,vision;
    String targetPackage="com.termux",started;
    EditText input;Phone.Entry[] approved;
    Companion helper=new Companion(this);LivePanel panel=new LivePanel(this);Controls live=this;
    boolean stopReady(){return !closing;}
    void cancel(String reason){panel.clear();layout(0);}
    void hint(String s){} void layout(int m){mode=m;helper.ui.clear();}
    int dp(int i){return i;}
    <T>T getSystemService(Class<T> type){return null;}
    void calm(boolean on){}
    void start(String goal,Phone.Entry[] apps,boolean watch,boolean image,boolean audio,boolean demo,LiveFast local,Live.Prior prior){
        runs++;vision=image;started=goal;approved=apps;
    }
}
public class TestLivePanel {
    public static void main(String[] args){
        Controls c=new Controls();LivePanel p=c.panel;Companion h=c.helper;
        String goal="Vergelijk de routes en schrijf een kort overzicht.";
        String plan="Laat Codex plannen";
        p.preview(goal,false);
        assert ModelLink.sent==null;
        h.tap(plan);assert goal.equals(ModelLink.sent);h.tap("Stop");
        assert ModelLink.stops==1;
        p.preview("Vind een route voor morgen",false);
        ModelLink.returnPlan("Maps");
        assert h.ui.containsKey(plan)&&!h.ui.containsKey("Start")&&c.runs==0;
        h.tap(plan);ModelLink.returnPlan("Maps","Ontbreekt");
        assert !h.ui.containsKey("Start")&&h.shown.contains("Ontbreekt");
        h.tap("Kies app");h.tap("Klaar");
        assert h.ui.containsKey("Start")&&!h.ui.containsKey("Deel + start");
        h.tap("Vensterbeeld");assert h.ui.containsKey("Deel + start");
        p.preview(goal,false);
        h.tap(plan);ModelLink.returnPlan("Maps","Notities");
        assert c.runs==0&&h.shown.contains("com.google.android.apps.maps")&&h.shown.contains("staat nog uit");
        h.tap("Start");
        assert c.runs==1&&goal.equals(c.started)&&!c.vision&&c.approved.length==2;
        assert c.approved[0]==PhoneApps.maps&&c.approved[1]==PhoneApps.notes;
        p.preview("Wat betekent dit?",false);
        h.tap(plan);ModelLink.returnPlan();
        assert h.ui.containsKey("Sluit")&&!h.ui.containsKey("Start");
        p.preview("Open Maps",false);
        assert !h.ui.containsKey(plan);
        p.preview("Vergelijk de opties",true);
        assert !h.ui.containsKey(plan);
        p.preview("Vergelijk de opties",false,Live.Prior.from("Eerder","Uitleg"));
        assert !h.ui.containsKey(plan);
        p.preview("Doe een betaling",false);
        assert !h.ui.containsKey(plan)&&!h.ui.containsKey("Start")&&c.runs==1;
        c.targetPackage=PhoneApps.maps.pkg;
        p.imagePreview("Controleer het scherm",true);
        assert h.ui.containsKey("Deel + start")&&!h.ui.containsKey("Start")&&c.runs==1;
        h.tap("Opties");assert h.ui.containsKey("Meekijken");
        h.tap("Klaar");assert h.ui.containsKey("Deel + start")&&c.runs==1;
        c=new Controls();p=c.panel;h=c.helper;
        p.request("Open Maps");assert c.armed!=null&&c.runs==0;
        c.cancel("STOP");c.armed.run();assert c.runs==0;
        p.request("Open Maps");c.armed.run();assert c.runs==1&&c.approved[0]==PhoneApps.maps;
        c.armed=null;
        p.preview("Open Maps",false);assert h.ui.containsKey("Start")&&c.armed==null;
        ModelLink.grants.forget();
        String query="Zoek in Maps de knop Favorieten en bekijk de opties";
        p.request(query);assert c.armed==null&&h.ui.containsKey("Start");
        h.tap("Start");assert c.runs==2;
        p.request(query);assert c.armed==null&&h.ui.containsKey("Start");h.tap("Start");assert c.runs==3;
        c.armed=null;
        p.request("Vergelijk Maps en Notities");assert h.ui.containsKey("Deel + start")&&c.armed==null;
        ModelLink.grants.remember(new Phone.Entry[]{PhoneApps.maps});
        p.request(query);ModelLink.grants.forget();c.armed.run();
        assert c.runs==3&&h.ui.containsKey("Start");
        c.armed=null;
        p.request("Doe een betaling");assert !h.ui.containsKey("Start")&&c.armed==null;
        c.enabled=false;p.request("Open Maps");assert h.ui.containsKey("Start")&&c.armed==null;
        c.enabled=true;p.request("Wat is een dolfijn?");assert "Wat is een dolfijn?".equals(ModelLink.sent);
        c.cancel("stop");ModelLink.returnPlan("Maps");assert c.runs==3;
        p.offer(goal,new LinkFrame.Result("Ik controleer de reistijden.",Arrays.asList("Maps"),true));
        assert c.runs==3&&h.ui.containsKey("Deel + start")&&!h.ui.containsKey("Start");
        h.tap("Deel + start");assert c.runs==4&&c.vision&&goal.equals(c.started);
        c=new Controls();p=c.panel;h=c.helper;c.all=true;ModelLink.grants.forget();
        p.request(query);assert c.armed!=null;c.armed.run();assert c.runs==1&&!c.vision;
        c.armed=null;p.request("Vergelijk Maps en Notities");
        assert c.armed==null&&h.shown.contains("Eén akkoord")&&h.shown.contains("Maps")&&h.shown.contains("Notities");
        h.tap("Deel + start");assert c.runs==2&&c.grants==1&&c.approved.length==2&&c.vision;
        c.armed=null;p.preview(query,false);assert c.armed==null&&h.ui.containsKey("Start");
        LinkFrame.Result maps=new LinkFrame.Result("Kijk in Maps",Arrays.asList("Maps"),false);
        p.offer(query,maps);assert c.armed!=null;c.all=false;c.armed.run();assert c.runs==2;
        c.all=true;c.armed=null;p.offer(query,maps);c.armed.run();assert c.runs==3;
        LinkFrame.Result image=new LinkFrame.Result("Bekijk de kaart",Arrays.asList("Maps"),true);
        c.armed=null;p.offer(query,image);assert c.armed==null;
        h.tap("Start zonder beeld");assert c.runs==4&&!c.vision&&c.grants==2;
        p.offer(query,image);Runnable outdated=h.ui.get("Deel + start");c.cancel("STOP");outdated.run();assert c.runs==4;
        ModelLink.grants.rememberImages(Arrays.asList(PhoneApps.maps));
        p.offer(query,image);assert c.armed!=null;c.armed.run();assert c.runs==5&&c.vision;
        p.offer(query,image);assert c.armed!=null;c.armed.run();assert c.runs==6&&c.vision;
        c.armed=null;p.offer("Welke routes zijn het snelst?",image);assert c.armed==null;
        h.tap("Start zonder beeld");assert c.runs==7&&!c.vision;
        p.offer(query,image);assert c.armed!=null;ModelLink.grants.forgetImages();c.armed.run();
        assert c.runs==7&&h.ui.containsKey("Deel + start");
        c.armed=null;p.offer(query,image);assert c.armed==null;
        outdated=h.ui.get("Deel + start");c.cancel("STOP");outdated.run();assert c.runs==7;
        p.request(query);c.cancel("STOP");c.armed.run();assert c.runs==7;
        c.armed=null;p.offer("Open Maps",new LinkFrame.Result("Kies iets",Arrays.asList("Notities"),true));
        assert c.armed==null;
        c.armed=null;p.offer("Kies de kortste route",new LinkFrame.Result("Kaart",Arrays.asList("Onbekend"),true));
        assert c.armed==null;
        c=new Controls();p=c.panel;c.all=true;ModelLink.grants.forget();
        String example=DialogSize.controlGoal("Neem over, zoek in Chrome naar Van Gogh en open het eerste resultaat");
        assert LiveFast.searchTask(example);
        assert LiveFast.searchTask("Open Chrome en zoek naar bergen en bekijk het eerste resultaat");
        assert LiveFast.searchTask("Zoek op YouTube naar vogels en open de eerste video");
        assert !LiveFast.searchTask("Zoek naar bergen en open het eerste resultaat");
        assert !LiveFast.searchTask("Zoek in Chrome naar bergen en betaal de rekening");
        assert !LiveFast.searchTask("Zoek in Chrome naar bergen en open geen resultaat");
        assert !LiveFast.searchTask("Zoek in Chrome naar bergen");
        p.request(example);assert c.armed==null;
        h=c.helper;h.tap("Start zonder beeld");
        assert c.runs==1&&c.approved.length==1&&c.approved[0]==PhoneApps.chrome&&!c.vision;
        assert c.started.equals(example)&&"Van Gogh".equals(LiveFast.firstSearch(c.started,c.approved[0]));
        c.automatic=true;p.request(example);c.armed.run();assert c.inspect&&!c.vision;
        p.offer(query,image);c.armed.run();assert c.vision&&c.routes==1;
        c.armed=null;p.offer("Welke routes zijn het snelst?",image);assert c.armed==null;
        h.tap("Start zonder beeld");assert !c.vision;
        c.armed=null;p.offer(query,image);assert c.armed!=null;
        int before=c.runs;c.automatic=false;c.armed.run();assert c.runs==before;
        c.automatic=true;p.request(example);c.cancel("STOP");c.armed.run();assert c.runs==before;
        assert TextCommand.parse("typ: hallo").insertNow(0,0);
        assert !TextCommand.parse("typ: hallo").insertNow(0,1);
        assert !TextCommand.parse("plak").insertNow(2,2);
        assert !TextCommand.parse("typ: verwijder dit").insertNow(0,0);
        c=new Controls();p=c.panel;c.all=true;c.targetPackage=PhoneApps.chrome.pkg;
        Live.Prior earlier=Live.Prior.from("Open Chrome","Klaar");
        p.followHere("Lees verder",earlier);assert c.armed!=null;c.armed.run();
        assert c.runs==1&&c.approved[0]==PhoneApps.chrome&&!c.vision;
        c.armed=null;p.followHere("Open Maps",earlier);assert c.armed==null;
        p.followHere("Betaal de rekening",earlier);assert c.armed==null;
        p.request("Pauzeer de video");assert c.armed!=null;c.armed.run();
        assert c.runs==2&&c.approved[0]==PhoneApps.chrome;
        assert DirectAccess.quick("",Moves.parse("swipe omhoog 3x"));
        assert DirectAccess.quick("",Moves.parse("tik op Zoeken"));
        assert DirectAccess.quick("home",Collections.emptyList());
        assert !DirectAccess.quick("stop",Collections.emptyList());
        assert !DirectAccess.quick("",Moves.parse("tik op Versturen"));
        assert !DirectAccess.quick("",Moves.parse("tik op Zoeken 2x"));
        assert !DirectAccess.quick("",Moves.parse("tik 5"));
        assert !DirectAccess.quick("",Moves.parse("veeg naar links"));
        c=new Controls();p=c.panel;c.all=true;
        String research="Onderzoek met mijn browser welke dagtochten mogelijk zijn voor €80.";
        LinkFrame.Result browser=new LinkFrame.Result("Ik bekijk de bronnen.",Arrays.asList("Chrome"),false);
        p.offer(research,browser);h=c.helper;
        assert h.ui.containsKey("Deel + start")&&!h.ui.containsKey("Start")&&h.shown.contains("openbare zoektermen");
        h.tap("Deel + start");assert c.runs==0&&research.equals(ModelLink.sent);
        h.tap("Stop");ModelLink.returnWeb("wandelingen met gids");assert c.runs==0;
        p.offer(research,browser);h.tap("Start zonder beeld");
        assert !c.vision&&c.webPlan==null&&c.runs==1&&c.withoutImageButton;
        p.offer(research,browser);h.tap("Deel + start");
        ModelLink.returnWeb("dagtocht per trein","wandelingen met gids");
        assert c.grants==2&&c.vision&&!c.withoutImageButton&&c.webPlan!=null&&c.approved[0]==PhoneApps.chrome;
        assert !c.webPlan.google&&c.webPlan.permits(research,PhoneApps.chrome.pkg,0,"dagtocht per trein");
        p.offer(research,browser);h.tap("Deel + Google");
        ModelLink.returnWeb("dagtocht per trein","wandelingen met gids");
        assert c.webPlan.google&&c.webPlan.permits(research,PhoneApps.chrome.pkg,0,"dagtocht per trein");
        assert !c.webPlan.permits(research,PhoneApps.maps.pkg,0,"dagtocht per trein");
        assert !c.webPlan.permits(research,PhoneApps.chrome.pkg,1,"dagtocht per trein");
        assert !c.webPlan.permits(query,PhoneApps.chrome.pkg,0,"dagtocht per trein");
        assert !c.webPlan.permits(research,PhoneApps.chrome.pkg,0,"schermtekst");
        assert BrowserSearch.Plan.from(research,Arrays.asList(PhoneApps.chrome),Arrays.asList("abc@example.org"))==null;
        assert BrowserSearch.Plan.from(research,Arrays.asList(PhoneApps.maps),Arrays.asList("wandeling"))==null;
        assert BrowserSearch.Plan.from(research,Arrays.asList(PhoneApps.chrome),Arrays.asList("betaling per uur",
            "betaalde gids","wandelen betaald parkeren")).terms.size()==3;
        assert BrowserSearch.Plan.from(research,Arrays.asList(PhoneApps.chrome),Arrays.asList("dit","DIT"))==null;
        c=new Controls();p=c.panel;c.all=true;
        int[] routed={0};Runnable fallback=()->routed[0]++;
        p.named("Open Maps en ga naar Instellingen",fallback);
        assert c.armed!=null&&c.runs==0&&routed[0]==0;
        c.armed.run();assert c.runs==1&&c.approved[0]==PhoneApps.maps&&!c.vision;
        c.armed=null;p.named("Vergelijk Maps en Chrome. Eindig in Maps.",fallback);
        assert c.armed==null;c.helper.tap("Deel + start");assert c.runs==2&&c.approved.length==2&&routed[0]==0;
        p.named("Open Chrome en ga naar Menu",fallback);c.cancel("STOP");c.armed.run();assert c.runs==2;
        p.named("Open onbekend en zoek dan in Chrome",fallback);
        p.named("Vergelijk Maps en Chrome",fallback);
        p.named("Open Chrome en betaal",fallback);
        c.all=false;p.named("Open Chrome en ga naar Menu",fallback);
        assert c.runs==2&&routed[0]==4;
        c=new Controls();p=c.panel;c.all=true;h=c.helper;
        String note="Maak in Notities een nieuwe notitie en schrijf één zin over regen.";
        p.request(note);assert c.armed==null&&h.shown.contains("Eén akkoord")&&h.shown.contains("leeg tekstvak");
        assert !h.shown.contains("keurt de tekst")&&h.ui.containsKey("Start");
        Runnable accept=h.ui.get("Start");
        accept.run();accept.run();
        assert c.grants==1&&c.runs==1&&!c.vision&&c.approved[0]==PhoneApps.notes;
        p.request(note);Runnable previous=h.ui.get("Start");p.request(note);
        previous.run();assert c.grants==1;
        p.request(note);h.tap("Opties");
        assert h.shown.contains("Eén akkoord")&&h.ui.containsKey("Vensterbeeld");
        previous=h.ui.get("Start");h.tap("Vensterbeeld");previous.run();assert c.grants==1;
        h.tap("Deel + start");assert c.grants==2&&c.vision;
        assert !ModelLink.grants.imagesAllowed(Arrays.asList(PhoneApps.notes));
        p.request(note);c.enabled=false;h.tap("Start");
        assert c.grants==2&&c.runs==2&&!h.shown.contains("Eén akkoord");
        h.tap("Start");assert c.runs==3&&c.grants==2;
        c.enabled=true;p.request(note);h.tap("Opties");h.tap("Opties");h.tap("Tempo   ·   snel");h.tap("Klaar");
        assert !h.shown.contains("Eén akkoord");h.tap("Start");assert c.runs==4&&c.grants==2;
        p.preview("Bekijk het scherm",true);assert !h.shown.contains("Eén akkoord");
        p.request("Lees Maps en noteer in Notities een samenvatting.");
        assert c.armed==null&&h.shown.contains("in Notities een leeg tekstvak");
        h.tap("Start zonder beeld");assert c.runs==5&&c.grants==3&&!c.vision&&c.approved.length==2;
        assert DirectAccess.draftTarget("Schrijf in Maps en in Notities een zin.",Arrays.asList(PhoneApps.maps,PhoneApps.notes))==-1;
        c=new Controls();p=c.panel;c.all=true;h=c.helper;c.targetPackage=PhoneApps.chrome.pkg;
        for(String s:new String[]{"Lees dit scherm en schrijf in Notities wat het onderwerp is.",
                "Open Chrome, lees de pagina en maak een notitie met de titel.",
                "Zoek de prijs in Chrome. Zet het resultaat in Notities.",
                "Lees de pagina in Chrome en maak in Notities een nieuwe notitie."}){
            int runs=c.runs;
            assert NoteRequest.needsScreen(s)&&!NoteRequest.accepts(s)&&TextCommand.wantsDraft(s);
            p.request(s);assert c.armed==null&&h.shown.contains("in Notities een leeg tekstvak"):h.shown;
            h.tap("Deel + start");
            assert c.runs==runs+1&&c.vision&&c.grants==c.runs&&c.approved.length==2;
            assert c.approved[0]==PhoneApps.chrome&&c.approved[1]==PhoneApps.notes;
        }
        p.request("Lees de pagina in Onbekend en maak een notitie met de titel.");
        assert c.armed==null&&!h.ui.containsKey("Start")&&h.shown.contains("bronapp");
        h.tap("Kies app");h.tap("Klaar");assert !h.ui.containsKey("Start");
        p.request("Lees de route in Maps en schrijf de reistijd in Notities.");
        assert h.shown.contains("Maps")&&!h.shown.contains("Chrome")&&h.shown.contains("Notities");
        h.tap("Deel + start");assert c.approved.length==2&&c.approved[0]==PhoneApps.maps&&c.approved[1]==PhoneApps.notes;
        c=new Controls();p=c.panel;c.all=true;h=c.helper;c.targetPackage=PhoneApps.chrome.pkg;
        for(String s:new String[]{"Zoek in Chrome naar boeken over geld",
                "Zoek in Maps de plaats Delft en toon het centrum",
                "Open Chrome en zoek naar deel 2 van de serie",
                "Vergelijk in Chrome boeken van minder dan € 20",
                "Open Chrome en zoek naar een bank voor de woonkamer"}){
            int runs=c.runs;
            p.request(s);
            assert !h.shown.contains("blijft Live uit")&&h.shown.contains("Eén akkoord"):h.shown;
            assert GoalInput.fromBar(s)&&c.armed==null&&c.runs==runs;
            h.tap(h.ui.containsKey("Start")?"Start":"Start zonder beeld");assert c.runs==runs+1&&!c.vision&&c.grants==c.runs;
        }
        int priorRuns=c.runs;
        p.request("Typ mijn pincode 123456 in Chrome");
        assert !h.ui.containsKey("Start")&&!h.ui.containsKey("Deel + start")&&!h.shown.contains("123456")&&c.runs==priorRuns;
        p.request("Open Chrome en verstuur het");
        assert h.shown.contains("laatste bevestiging")&&c.armed==null&&c.runs==priorRuns;
        // A visible list marker can have the name of an installed app.
        // Never launch the app or offer to share the screen for this.
        for(String verb:new String[]{"Scrol","Scroll","Blader"}){
            c=new Controls();p=c.panel;c.all=true;c.automatic=true;c.targetPackage=PhoneApps.notes.pkg;
            String s=verb+" omlaag totdat je de knop Maps ziet.";
            p.request(s);assert c.armed!=null;
            c.armed.run();assert c.runs==1&&c.approved.length==1&&c.approved[0]==PhoneApps.notes;
            assert s.equals(c.started)&&!c.vision&&!c.inspect;
            p.request(s);c.cancel("STOP");c.armed.run();assert c.runs==1;
            c=new Controls();p=c.panel;c.all=true;c.targetPackage="com.termux";
            p.request(s);assert c.armed==null&&c.runs==0;
        }
        System.out.println("OK LivePanel • named apps without planning turn, STOP, separate consent, revocation, ambiguous fallback");
    }
}
