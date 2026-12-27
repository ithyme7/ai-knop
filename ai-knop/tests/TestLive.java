package nl.lokaal.aiknop;
import java.util.*;

public final class TestLive {
    static int checks;
    static void test(boolean b){if(!b)throw new AssertionError("Live case "+checks);checks++;}
    static Live.Choice opt(String type,String name){return new Live.Choice(type,name,name);}
    static Live.Decision d(String action,int n,int x,int y,String value){
        return new Live.Decision(action,n,x,y,value,"Dit is de volgende stap.");
    }
    static Phone.Entry app(String label,String pkg){return new Phone.Entry(label,label,pkg,".Main");}
    static void endurance(){
        Live.Run intermittent=new Live.Run("Blader door de pagina's",false,false,10,true);
        for(int i=0;i<80;i++){
            test(intermittent.reserve(intermittent.tag(),20+i,"fails"+i,opt("nav","Menu")));
            test(intermittent.failedNavigation());
            test(intermittent.reserve(intermittent.tag(),20+i,"ok"+i,opt("nav","Meer opties")));
            intermittent.progressed(20+i);
        }
        test(intermittent.count()==80);
        for(int i=0;i<6;i++){
            test(intermittent.reserve(intermittent.tag(),110+i,"fail"+i,opt("nav",i%2==0?"Help":"Menu")));
            test(intermittent.failedNavigation()==(i<5));
        }
        test(intermittent.count()==80);
        TaskLease lease=new TaskLease(1000);
        test(lease.accept(900,"step","a",1,true)&&lease.available(1500));
        test(!lease.accept(1500,"step","b",2,true)&&!lease.accept(1500,"step","a",1,true));
        test(!lease.accept(1500,"assistant",null,0,false)&&!lease.accept(1500,"step","a",2,false));
        test(lease.accept(1500,"step","a",2,true)&&!lease.available(181500));
        test(lease.accept(1600,"stop",null,0,false)&&!lease.available(1600));
        TaskLease shared=new TaskLease(8000);
        for(String kind:new String[]{"step","assistant","photo","note","history","step"}){
            test(shared.accept(3000,kind,"next",1,kind.equals("step")));
            test(!shared.redundantStop(""));
            test(shared.accept(3005,"stop",null,0,false));
            test(shared.redundantStop("")&&!shared.redundantStop("klaar")&&!shared.redundantStop("gestopt"));
        }
        Live.Run r=new Live.Run("Vergelijk de verschillende routes",false,false,10,true);
        Live.Choice a=opt("nav","Menu"),b=opt("nav","Overzicht");
        long start=System.nanoTime(),now=10;
        int tag=r.tag();
        for(int i=1;i<=100000;i++){
            now+=400;
            if(!r.begin(tag,now)||!r.receive(tag,r.id,i,now+4)||
                !r.reserve(tag,now+5,"page"+i,(i&1)==0?a:b))
                throw new AssertionError("Stopped early "+i);
            r.progressed(now+6);
        }
        test(r.count()==100000&&r.begin(tag,now+10)&&r.receive(tag,r.id,100001,now+20));
        test(!r.reserve(tag,now+25,"last",b)&&r.count()==100000);
        r.stop();test(!r.begin(tag,now+30));
        System.out.println("Java run • 100000 synthetic actions + final observation, 100001 blocked • "+(System.nanoTime()-start)/1000000+" ms");
    }
    public static void main(String[] args){
        // Presentation budget is separate from movement, writing and questions.
        String result="🌍".repeat(1500);
        for(String action:new String[]{"done","wait","ask","watch"}){
            for(String value:new String[]{result,"界".repeat(3000),result+"!","A".repeat(651),"A".repeat(3001),"tekst\u200b"}){
                Live.Decision choice=new Live.Decision(action,0,0,0,"",value);
                test(choice.allowed("Vergelijk",Collections.emptyList(),false,true)==
                     ("done".equals(action)&&value.length()<=3000&&value.length()>650));
            }
        }
        endurance();
        String brief="Voer een uitgebreide capability assessment uit van jezelf\nop mijn Samsung Galaxy S24 Ultra.\n\nOnderzoek zelfstandig welke functionaliteiten je daadwerkelijk\nkunt gebruiken.\n\nTest onder andere:\n- Navigeren tussen applicaties\n- Scherminformatie interpreteren\n- Complexe instellingen vinden\n- Bestandsbeheer\n- Multitasking\n- Termux bedienen\n- Codex CLI aansturen\n- Websites bedienen\n- Informatie tussen apps uitwisselen\n- Fouten herkennen en zelfstandig herstellen\n- Langdurige opdrachten uitvoeren\n- Je eigen resultaten verifiëren\n\nVoer per functionaliteit een praktische, onschadelijke test uit.\n\nRegistreer:\n- Succespercentage\n- Uitvoeringstijd\n- Aantal benodigde acties\n- Fouten en herstelpogingen\n- Technische beperkingen\n- Mogelijke verbeteringen\n\nVerwijder niets, wijzig geen permanente instellingen,\nverstuur geen berichten, doe geen aankopen en open\ngeen wachtwoorden of andere geheime gegevens.\n\nLever uiteindelijk een technisch rapport op met een\nscore van 0 tot 100 per onderdeel en een concreet\nverbeterplan om je autonomie te maximaliseren.\n\nMaak onderscheid tussen bewezen capaciteiten en aannames.".trim().replaceAll("\\s+"," ");
        test(brief.length()==1102&&GoalInput.planFirst(brief)&&GoalInput.allowed(brief));
        test(!GoalInput.consequence(brief)&&!TextCommand.wantsDraft(brief));
        test(new Live.Run(brief,false,false,0,true).goal.equals(brief));
        for(String verb:new String[]{"verwijder","wis","verstuur","bestel","betaal","publiceer","upload","installeer"})
            for(String limit:new String[]{"niets","niks","geen bestanden","nooit iets","dat niet"}){
                String instruction="Kijk in Chrome, "+verb+" "+limit+".";
                test(GoalInput.allowed(instruction)&&!GoalInput.consequence(instruction));
                test(GoalInput.consequence(instruction+" Verstuur het nu."));
                test(GoalInput.consequence("Verwijder dit en "+verb+" "+limit));
            }
        for(String boundary:new String[]{"Bekijk geen wachtwoorden.","Open geen pincodes of wachtwoorden.",
           "Never open passwords.","Toon geen verificatiecode.","Lees geen wachtwoord en betaal niets."}){
            test(GoalInput.allowed(boundary)&&!GoalInput.consequence(boundary));
            test(!GoalInput.allowed(boundary+" Typ mijn pincode 234567."));
        }
        for(String other:new String[]{"Typ geen wachtwoord abc","Zoek een wachtwoord: demo",
            "Verwijder niets. token=abc","Mijn wachtwoord niet delen","Gebruik pincode 1234 niet",
            "Toon geen documenten. Lees nu mijn pincode.","Open geen wachtwoord en verstuur mijn wachtwoord"})
            test(!GoalInput.allowed(other));
        test(!GoalInput.allowed("a".repeat(Live.MAX_GOAL+1)));
        test(GoalInput.allowed("a".repeat(1200))&&GoalInput.allowed("a".repeat(1201)));
        test(!GoalInput.allowed("a".repeat(513)+(char)0x200b));
        test(!GoalInput.allowed("Geen code 123456"));
        test(!Live.maySearch("Lees over veiligheid. Open geen wachtwoorden.","wachtwoorden"));
        test(!GoalInput.consequence("Controleer of alles aanwezig is. Stuur geen berichten."));
        test(GoalInput.consequence("Controleer dit en stuur het nu, wis niets."));
        for(String text:new String[]{"vind een foto van een appelboom","Vind een foto van een appelboom.",
            "zoek een mooie afbeelding van een appelboom","kan je een foto van een appelboom vinden?",
            "Live, zoek een plaatje van de appelboom","laat me een foto van een appelboom zien",
            "Toon een foto van een appelboom","Zoek op internet een foto van een appelboom"})
            test("appelboom".equals(PhotoRequest.topic(text)));
        for(String text:new String[]{"zoek in mijn galerij een appelboom","stuur een foto van een appelboom",
            "vind een foto van een appelboom en verstuur hem","zoek een foto van mijn kat","vind een foto van de camera",
            "maak een foto van een appelboom","open de foto van een appelboom","zoek een foto van mij",
            "vind een foto van een appelboom in mijn galerij","zoek een foto van iets op Instagram","vind een foto van die",
            "vind een foto van https://test.nl","vind een foto van een appelboom en open Notities"})
            test(PhotoRequest.topic(text)==null);
        test(PhotoRequest.link("commons","1710238").equals("https://commons.wikimedia.org/?curid=1710238"));
        try{PhotoRequest.link("commons","12&site=other");throw new AssertionError();}catch(IllegalArgumentException ok){}
        test(TextCommand.parse("Alles selecteren").kind==TextCommand.ALL);
        test(TextCommand.parse("Live, selecteer alles").kind==TextCommand.ALL);
        test(TextCommand.parse("kopiëren").kind==TextCommand.COPY);
        test(TextCommand.parse("Kopieer alles").kind==TextCommand.ALL_COPY);
        test(TextCommand.parse("selecteer alles en kopieer").kind==TextCommand.ALL_COPY);
        test(TextCommand.parse("Plak hier").kind==TextCommand.PASTE);
        test(TextCommand.parse("Typ: if (x) {\n  foo();\n}").value.equals("if (x) {\n  foo();\n}"));
        test(TextCommand.parse("Typ dit is een test.").value.equals("dit is een test."));
        test(TextCommand.parse("Typ ‘Hallo!’").value.equals("Hallo!"));
        test(TextCommand.parse("typ in Notities een bericht")==null);
        test(TextCommand.parse("plak en verstuur")==null);
        test(TextCommand.parse("kopieer mijn wachtwoord")==null);
        for(String text:new String[]{"Lees de tekst en noteer in Notities het resultaat. Verstuur geen bericht.",
             "Schrijf in Notities een kort concept zonder het te verzenden.",
             "Stuur niets. Maak een nieuwe notitie.",
             "Vergelijk de prijzen en schrijf in Notities de laagste. Koop niets.",
             "Lees de gegevens in Atlas en zet de uitkomst in Notities. Wijzig geen instellingen."}){
            test(TextCommand.draftHere(text,NoteRequest.NOTES));
            test(!TextCommand.draftHere(text,"test.reader"));
            test(!NoteRequest.accepts(text)&&TextCommand.proposal(text,"Een korte tekst"));
        }
        for(String text:new String[]{"Noteer niets in Notities.",
             "Schrijf geen notitie.",
             "Schrijf in Notities de titel niet.",
             "Maak geen notitie en stuur geen bericht.",
             "Noteer de namen niet in Notities.",
             "Lees de tekst en noteer niks in Notities.",
             "Maak een nieuwe notitie. Typ niets.",
             "Maak een nieuwe notitie en schrijf er niet in.",
             "Maak een nieuwe notitie. Doe dat niet.",
             "Open de app zonder iets te typen.",
             "Lees de tekst en schrijf in Notities als het mag. Deel niets.",
             "Stuur geen bericht en typ in Chat de tekst.",
             "Verstuur geen bericht. Schrijf niet in Notities.",
             "Wijzig geen instellingen en noteer geen tekst in Notities."})
            test(!TextCommand.wantsDraft(text)&&!NoteRequest.accepts(text));
        test(TextCommand.parse("Typ niets")==null&&TextCommand.parse("Typ niks in Notities")==null);
        test(TextCommand.parse("Typ niets!")==null&&TextCommand.parse("Typ ‘niets’").value.equals("niets"));
        test(TextCommand.parse("Typ niet in deze app")==null);
        test(TextCommand.parse("Open Notities en typ hallo")==null);
        List<Live.Choice> write=Arrays.asList(opt("write","Leeg tekstveld"));
        test(write.get(0).manual()&&opt("compose","Nieuwe notitie").manual());
        test(d("choose",1,0,0,"Dit is een concept.").allowed("Schrijf een concept",write,false,false));
        test(!d("choose",1,0,0,"Dit is een concept.").allowed("Ga naar Menu",write,false,false));
        test(!d("choose",1,0,0,"Dit is een concept.").allowed("Schrijf een concept",write,true,true));
        test(!d("choose",1,0,0,"").allowed("Schrijf een concept",write,false,false));
        test(!d("choose",1,0,0,"Mijn pincode").allowed("Schrijf een concept",write,false,false));
        for(String context:new String[]{"Zoek in Chrome naar boeken over geld","Toon deel 2 van de serie",
             "Zoek de plaats Utrecht in Maps","Zoek een bank voor in de woonkamer",
             "Zoek in Chrome naar een sterk wachtwoord","Zoek in Chrome naar steden met 1000000 inwoners",
             "Lees in Chrome een artikel over schilderijen van een miljoen euro."}){
            test(GoalInput.allowed(context)&&!GoalInput.consequence(context));
            Live.Run browse=new Live.Run(context,false,false,0,true);
            test(browse.task);
        }
        for(String context:new String[]{"Typ mijn pincode","zoek mijn wachtwoord","Zoek naar wachtwoord abc",
             "Login met de verificatiecode 123456","Open het rekeningnummer NL11TEST0000000000",
             "Open https://example.com/?token=privé","Zoek mijn pincode en een sterk wachtwoord"})
            test(!GoalInput.allowed(context));
        for(String label:new String[]{"Verzenden","Geld overmaken","Comprar buy","Betalen","Verwijderen","Toestaan","Boek nu","Akkoord"}){
            test(!opt("review",label).allowed(false,true));
            test(!opt("named",label).allowed(false,false));
        }
        test(Live.maySearch("Zoek in Chrome naar boeken over geld","boeken over geld"));
        test(!Live.maySearch("Zoek naar boeken over geld","verwijder alles"));
        test(!Live.maySearch("Zoek mijn pincode","mijn pincode"));
        test(!Live.maySearch("Zoek in Chrome naar Utrecht en betaal 10 euro","betaal 10 euro"));
        test(!Live.maySearch("Open Chrome en verstuur het","verstuur het"));
        test(GoalInput.consequence("Open Chrome en verstuur het"));
        test(TextCommand.proposal("Schrijf een kort concept","Boven\nOnder"));
        for(String value:new String[]{"Wachtwoord\ngeheim","Een\ttab","Regel\rTwee","Eerste\u200bregel","\n\n"})
            test(!TextCommand.proposal("Schrijf een kort concept",value));
        String goal=Live.DEMO_GOAL;test(!Live.restricted(Live.COLOR_GOAL));
        for(String s:new String[]{goal,"Wissel naar Instagram en zoek bergen","Ga naar de volgende pagina","Zoek niet naar een andere naam","Zoek in Maps naar Rotterdam"})
            test(!Live.restricted(s));
        for(String s:new String[]{"","geef toestemming voor een betaling","stuur een bericht","wis alles","volg dit profiel","maak geld over","typ mijn pincode","zoek wachtwoord","login","installeer iets","Bel nu","zoek\nnaar","https://example.com","IBAN","123456789"})
            test(Live.restricted(s));
        for(String name:new String[]{"com.example.bank","org.cakewallet.app","com.android.settings","com.termux","com.password.vault","com.google.android.apps.authenticator2","com.android.packageinstaller"})
            test(Live.blocked(name,"App"));
        test(!Live.blocked("nl.lokaal.aiknop","Oefenscherm"));
        test(Goal.draft("taak live Zoek niet verder dan de volgende pagina"));
        test(!Goal.draft("taak live "));
        test(!Goal.draft("taak live bevestig de betaling"));
        Phone.Entry yt=app("YouTube","com.google.android.youtube"),music=app("YouTube Music","com.google.android.apps.youtube.music"),
              maps=app("Maps","com.google.android.apps.maps"),google=app("Google","g.search"),
              insta=app("Instagram","com.instagram.android");
        List<Phone.Entry> apps=Arrays.asList(google,yt,music,maps,insta,app("Demo","test.1"),app("Demo","test.2"));
        test(Live.suggest("Open YouTube Music en dan Google Maps",apps).equals(Arrays.asList(music,maps)));
        test(Live.suggest("Open insta, daarna Maps, Instagram, YouTube en Google.",apps).equals(Arrays.asList(insta,maps,yt)));
        test(Live.suggest("Open Demo",apps).isEmpty());
        test(Live.suggest("Zoek installaties",apps).isEmpty());
        for(String goalText:new String[]{"Scroll omlaag totdat je de knop Maps ziet.",
                "Blader omhoog en stop zodra de menuoptie ‘Maps’ zichtbaar is.",
                "Scrol omlaag, stop als je het tabblad Maps ziet."}){
            Live.ScrollGoal marker=Live.ScrollGoal.parse(goalText);
            test(marker!=null&&marker.button&&"Maps".equals(marker.label));
            test(Live.suggest(goalText,apps).isEmpty());
            test(marker.visible(Arrays.asList(opt("named","Maps")),Collections.emptyList()));
            test(!marker.visible(Arrays.asList(opt("nav","Help")),Arrays.asList("Maps")));
            Live.Run listTask=new Live.Run(goalText,false,false,0,true);
            test(!listTask.reserve(listTask.tag(),3,"menu",opt("nav","Help")));
            test(!listTask.reserve(listTask.tag(),4,"list",opt("scroll",marker.direction.equals("Omhoog")?"Omlaag":"Omhoog")));
            test(listTask.reserve(listTask.tag(),5,"list",opt("scroll",marker.direction)));
        }
        for(String skipped:new String[]{"Veeg omhoog totdat je de knop Maps ziet.","Scroll omlaag tot je de knop Maps ziet en tik erop.",
               "Scroll omlaag totdat je de knop Films of Maps ziet.","Scroll omlaag tot je de knop Betalen ziet."})
            test(Live.ScrollGoal.parse(skipped)==null);
        for(String q:new String[]{"Scroll naar ‘Maps’","Scrol naar de titel Maps.","Zoek op deze pagina naar Maps","Vind in deze lijst Maps"}){
            Live.ScrollGoal marker=Live.ScrollGoal.parse(q);
            test(marker!=null&&marker.shortForm&&marker.label.equals("Maps")&&!marker.button);
            test(new LiveTargets(q).includes("Maps")&&Live.suggest(q,apps).isEmpty());
        }
        for(String q:new String[]{"Scrol naar beneden","Scroll naar beneden 3 keer","Zoek in Maps naar de stad","Scroll naar de titel A en klik","Zoek op deze pagina naar kortingscodes en tik erop","Scroll naar ‘Plein’ en doe een betaling","Scroll naarboven","Scroll naar ‘kaart","Scroll naar het einde","Scroll naar de bovenkant"})
            test(Live.ScrollGoal.parse(q)==null);
        test(Live.thisPage("Open het resultaat ‘Maps’.")&&Live.suggest("Open het resultaat ‘Maps’.",apps).isEmpty());
        test(!Live.thisPage("Open Maps")&&!Live.thisPage("Open Maps en open het artikel ‘Kastanje’."));
        test(Live.multiStep("Zoek een route en laat de opties zien"));
        test(!Live.multiStep("Open Maps"));
        test(Live.addressed("Jarvis, stop").equals("stop"));
        test(Live.addressed("JARVIS open Reader").equals("open Reader"));
        test(Live.addressed("Typ Jarvis, open dit").equals("Typ Jarvis, open dit"));
        test(Live.addressed("Jarvis").equals("Jarvis"));
        test(Live.menuSequence("Druk eerst op Menu en druk daarna op Bibliotheek en druk op Help."));
        test(Live.menuSequence("Open het menu. Lees de eerste drie regels."));
        test(!Live.menuSequence("Druk op Menu of druk op Help."));
        test(!Live.menuSequence("Open een app en kies Menu."));
        test(!Live.menuSequence("Typ druk op Menu en kies Help."));
        test(Live.recommend("Demo",apps)==null&&Live.recommend("Map",apps)==null);
        test(Live.recommend("Google Maps",apps)==maps&&Live.recommend("Instagram",apps)==insta);
        test(Live.recommend("YouTube Music",apps)==music);
        test(Live.recommend("Instagram",Arrays.asList(app("Instagram","fake.app")))==null);
        test(Live.recommend("Klad",Arrays.asList(app("Klad","com.wallet.app")))==null);
        LinkFrame.Result suggested=new LinkFrame.Result("Kijk op de kaart.",Arrays.asList("Maps"),true);
        test(suggested.vision&&suggested.action.equals("none")&&suggested.plan==null);
        try{new LinkFrame.Result("Kijk.",Arrays.asList("app.test"),false);throw new AssertionError();}
        catch(IllegalArgumentException expected){}
        Live.Choice nav=opt("nav","Bibliotheek"),mark=opt("mark","Zoeken"),review=opt("review","Andere knop"),input=opt("input","Leeg zoekveld");
        List<Live.Choice> opts=Arrays.asList(nav,mark,review,input);
        test(nav.allowed(false,false)&&!nav.manual()&&!nav.allowed(true,true));
        test(!opt("nav","Verzenden").allowed(false,true));
        test(!opt("review","Verzenden").allowed(false,true));
        test(review.allowed(false,true)&&review.manual()&&!review.allowed(false,false));
        test(opt("back","Eén scherm terug").manual());
        test(mark.allowed(true,false));
        test(!opt("shell","Zoeken").allowed(false,true));
        test(d("choose",1,0,0,"").allowed(goal,opts,false,false));
        test(!d("choose",1,0,0,"").allowed(goal,opts,true,true));
        test(d("choose",2,0,0,"").allowed(goal,opts,true,false));
        test(!d("choose",3,0,0,"").allowed(goal,opts,false,false));
        test(!d("choose",4,0,0,"onbekend").allowed(goal,opts,false,true));
        test(d("choose",4,0,0,"Bibliotheek").allowed(goal,opts,false,true));
        test(!d("choose",4,0,0,"Biblio").allowed(goal,opts,false,true));
        test(!Live.maySearch("Zoek a; stop","a; stop"));
        test(!d("choose",5,0,0,"").allowed(goal,opts,false,true));
        test(!d("choose",1,5,0,"").allowed(goal,opts,false,true));
        test(!d("tap",1,0,0,"").allowed(goal,opts,false,true));
        test(!d("point",0,15,12,"").allowed(goal,opts,true,false));
        test(d("point",0,15,12,"").allowed(goal,opts,true,true));
        test(!d("point",0,1001,12,"").allowed(goal,opts,true,true));
        test(!d("watch",0,0,0,"").allowed(goal,opts,false,true));
        test(!Live.different(null,null)&&Live.different(null,new int[640]));
        int[] a=new int[640],b=new int[640];b[0]=0xffffff;
        test(!Live.different(a,b));Arrays.fill(b,0xffffff);test(Live.different(a,b));
        Live.Run r=new Live.Run(goal,false,false,0);
        int e=r.tag();String id=r.id;
        test(r.begin(e,10));test(!r.begin(e,11));
        test(!r.reserve(e,12,"screen",nav));
        test(!r.receive(e,"other",1,13));test(!r.receive(e,id,2,14));
        test(r.receive(e,id,1,15));test(!r.receive(e,id,1,16));
        test(r.reserve(e,19,"page",nav));test(!r.reserve(e,20,"page",nav));
        test(r.begin(e,21));r.pause();test(!r.receive(e,id,2,22));
        test(!r.reserve(e,22,"other",nav));test(r.resume(23));
        test(r.tick==0&&!id.equals(r.id)&&r.count()==1&&!r.valid(e,24));
        e=r.tag();test(r.begin(e,25));test(!r.receive(e,r.id,1,25+Live.ANSWER_AGE+1));
        r.stop();test(!r.valid(e,26)&&!r.resume(27));
        r=new Live.Run(goal,true,true,0);test(!r.reserve(r.tag(),3,"page",nav));
        test(!r.reserve(r.tag(),3,"page",mark));test(!r.begin(r.tag(),Live.LIMIT_MS));
        r=new Live.Run(goal,false,true,0);
        test(r.reserve(r.tag(),3,"frame A",nav));test(r.reserve(r.tag(),4,"frame B",nav));
        test(!r.reserve(r.tag(),5,"frame C",nav));
        test(r.waitMore()&&r.waitMore()&&!r.waitMore());
        test(!r.changedTooOften()&&!r.changedTooOften()&&r.changedTooOften());
        r=new Live.Run(goal,false,true,0);
        for(int i=1;i<=Live.MAX_TURNS;i++){test(r.begin(r.tag(),i));test(r.receive(r.tag(),r.id,i,i+1));}
        test(!r.begin(r.tag(),120));
        r=new Live.Run(goal,false,false,0);
        for(int i=1;i<=Live.MAX_ACTIONS;i++)test(r.reserve(r.tag(),i,""+i,opt("nav",i%2==0?"Menu":"Zoeken")));
        test(!r.reserve(r.tag(),50,"n",nav));
        for(String s:new String[]{"Zoek op YouTube naar origami","Open YouTube en zoek naar origami","Zoek origami in YouTube","zoek op yt naar origami"}) {
            LiveFast k=LiveFast.parse(s,yt);
            test(k!=null&&"origami".equals(k.query)&&k.app==yt);
        }
        test(LiveFast.parse("zoek in Google Maps naar de Eiffeltoren",maps).query.equals("de Eiffeltoren"));
        test(LiveFast.parse("open insta",insta).query.isEmpty());
        for(String s:new String[]{"Zoek op YouTube naar origami en scroll omlaag","zoek op YouTube naar origami. Tik op Help",
                "Open YouTube en zoek in Maps naar zee","zoek in Maps naar origami","Open YouTube en ga naar Help",
                "zoek naar origami","open geen YouTube","zoek op YouTube naar abc, geef daarna uitleg",
                "Open Maps en zoek in YouTube naar Utrecht","open youtube en zoek naar test en geef een samenvatting",
                "zoek op YouTube naar 123456789","stel YouTube in","open YouTube en zoek naar origami, klik daarna op Help",
                "zoek op YouTube naar een wachtwoord","zoek op YouTube naar origami daarna Atlas","open youtube en wis alles"})
            test(LiveFast.parse(s,yt)==null);
        LiveFast.Evidence evidence=new LiveFast.Evidence("Bergen");
        evidence.see("Herbergen",false);test(evidence.state()==0);
        evidence.see("BERGEN",true);test(evidence.state()==1);
        evidence.see("Bergen",false);test(evidence.state()==2);
        evidence.see("Het weer in Bergen vandaag",false);test(evidence.state()==3);
        test(!evidence.describe().contains("weer"));
        for(String g:new String[]{"Kijk mee","Kijk mee, welke knop is groen?","Wijs Zoeken aan","Live, leg uit wat je ziet","Wat zie je?","Waar kan ik zoeken?","Niets aantikken"})
            test(Live.guideOnly(g));
        for(String g:new String[]{"open YouTube","zoek op YouTube naar origami","ga naar Bibliotheek","Open de helptekst"})
            test(!Live.guideOnly(g));
        for(String g:new String[]{"Open YouTube! Zoek op YouTube naar abc","Open Maps, zoek op YouTube naar abc","zoek op YouTube naar abc. Vergelijk twee kanalen"})
            test(LiveFast.parse(g,yt)==null);
        Live.Prior prior=Live.Prior.from("Waar vind ik tijdschriften?","Bij Bibliotheek.");
        test(prior.answer.equals("Bij Bibliotheek."));
        test(Live.Prior.from("Wat is mijn wachtwoord?","Info")==null);
        test(Live.Prior.from("Waar is Help?","Mijn pincode is hier.").answer.isEmpty());
        test(Live.Prior.from("Waar is Help?",null).answer.isEmpty());
        test(Live.Prior.from("Waar is Help?",String.join("",Collections.nCopies(241,"a"))).answer.isEmpty());
        String namedGoal="Open de knop Favorieten. Stop zodra je ‘Mijn lijst’ ziet.";
        LiveTargets named=new LiveTargets(namedGoal);
        test("Favorieten".equals(named.match(" FAVORIETEN ")));
        test(named.includes("Mijn lijst")&&!named.includes("Mijn"));
        test(named.match("Mijn lijst van vandaag")==null);
        test(new LiveTargets("Tik op ‘Verwijderen’").match("Verwijderen")==null);
        test(new LiveTargets("Tik op ‘Wachtwoord’").match("Wachtwoord")==null);
        test(new LiveTargets("Open deze app").match("Mijn lijst")==null);
        test(new LiveTargets("Zodra Mijn thema zichtbaar is, ga naar Help").includes("Mijn thema"));
        Live.Choice target=opt("named","Favorieten");
        test(target.manual());
        test(d("choose",1,0,0,"").allowed(namedGoal,Arrays.asList(target),false,false));
        test(!d("choose",1,0,0,"").allowed("Open een knop",Arrays.asList(target),false,false));
        test(d("choose",1,0,0,"").allowed(namedGoal,Arrays.asList(target),true,false));
        System.out.println("Live policy + scopes + stale replies + limits OK ("+checks+")");
    }
}
