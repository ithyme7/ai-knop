package nl.lokaal.aiknop;
import android.graphics.*;
import android.text.*;
import android.view.*;
import android.view.inputmethod.*;
import android.widget.*;
import java.util.*;
import java.util.concurrent.Future;
import static nl.lokaal.aiknop.Controls.*;
import static android.view.ViewGroup.LayoutParams.*;

/** Explicit session scopes. An app list is computed on-device. Only the
 * selected app names and the reviewed settings belong to a live task. */
final class LivePanel {
    private final Controls c;private final Companion h;
    private static final int LIGHT=0xffc7dae3;
    private final List<Phone.Entry> selected=new ArrayList<>();
    private List<Phone.Entry> catalog=Collections.emptyList();
    private Future<?> lookup;
    private String goal="",current="";
    private Live.Prior prior;
    private boolean vision,watch,read,calm,partial;
    private boolean planning,advisedVision,quick,fromBar,withoutImageButton;
    private String proposal="",missing="";
    private int generation;
    LivePanel(Controls service){c=service;h=service.helper;}
    void clear(){
        generation++;if(lookup!=null)lookup.cancel(true);lookup=null;selected.clear();
        if(planning)ModelLink.stop();
        withoutImageButton=planning=advisedVision=quick=fromBar=false;proposal=missing="";
        catalog=Collections.emptyList();prior=null;goal=current="";vision=watch=read=calm=partial=false;
    }
    void preview(String text,boolean observe){
        preview(text,observe,null);
    }
    void request(String text){
        preview(text,false,null,false,true);
    }
    // No model round trip to select an app that the user has just named.
    // An ambiguous start returns to the same composer for normal routing.
    void named(String text,Runnable fallback){
        if(!c.stopReady())return;
        if(!c.allApps()||!ModelLink.live()||Live.restricted(text)||Live.guideOnly(text)||
           !text.matches("(?iu)^(?:open|start|ga naar|zoek in|zoek op|vergelijk|controleer in) .+")){
            fallback.run();return;
        }
        clear();goal=text;current=c.targetPackage;fromBar=true;
        int turn=generation;c.preparing("Apps controleren…");
        lookup=PhoneApps.available(c,null,items->{
            if(turn!=generation||c.mode!=VERIFY||!c.stopReady())return;
            lookup=null;catalog=items;selected.addAll(Live.suggest(goal,items));
            boolean comparison=text.matches("(?iu)^vergelijk .+");
            if(!selected.isEmpty()&&(!comparison||selected.size()>1&&
               text.matches("(?iu).*\\b(?:eindig|open|ga naar|wissel|keer terug)\\b.*"))&&
               DirectAccess.explicitStart(text,selected.get(0))&&schedule(turn,false))return;
            clear();fallback.run();
        });
    }
    void followHere(String text,Live.Prior context){
        preview(text,false,context,false,context!=null&&c.allApps());
    }
    // Only the foreground composer can enter here. Resolve proposed names
    // on the device and never give the planner the local catalogue.
    void offer(String text,LinkFrame.Result result){
        if(!GoalInput.allowed(text)||result.apps.isEmpty()||!c.stopReady())return;
        clear();goal=text;current=c.targetPackage;proposal=result.text;fromBar=true;
        int turn=generation;
        h.card("Apps controleren","Even…",null,"Stop",()->c.cancel("Gestopt"));
        lookup=PhoneApps.available(c,null,items->{
            if(generation!=turn||c.mode!=CARD||!c.stopReady())return;
            lookup=null;catalog=items;
            ArrayList<String> unresolved=new ArrayList<>();
            for(String label:result.apps){
                if("Huidige app".equalsIgnoreCase(label)){
                    if(!selected.stream().anyMatch(a->a.pkg.equals(current)))useCurrent();
                    if(!selected.stream().anyMatch(a->a.pkg.equals(current)))unresolved.add(label);
                    continue;
                }
                Phone.Entry app=Live.recommend(label,catalog);
                if(app==null)unresolved.add(label);
                else if(!selected.contains(app))selected.add(app);
            }
            missing=String.join(", ",unresolved);
            advisedVision=result.vision;
            vision=advisedVision&&missing.isEmpty()&&!selected.isEmpty()&&LiveImage.available(c);
            if(startProposal(turn))return;
            show();
        });
    }
    void imagePreview(String text,boolean observe){
        preview(text,observe||Live.guideOnly(text),null,true);
    }
    void preview(String text,boolean observe,Live.Prior context){
        preview(text,observe,context,false);
    }
    private void preview(String text,boolean observe,Live.Prior context,boolean image){
        preview(text,observe,context,image,false);
    }
    private void preview(String text,boolean observe,Live.Prior context,boolean image,boolean direct){
        clear();prior=context;goal=text;current=c.targetPackage;watch=observe;vision=image;
        quick=direct&&c.direct()&&!watch&&!image;
        fromBar=quick;
        String local=GoalInput.localReason(goal);
        if(!local.isEmpty()){
            LinearLayout a=h.card("Op je telefoon","Wijzig",this::edit,"Sluit",()->c.cancel(null));
            h.text(a,local,16,LIGHT);h.copyButton(a,local);return;
        }
        int turn=generation;
        if(quick)c.preparing("Even kijken…");
        else{
            LinearLayout loading=h.card("Kies je apps","Even…",null,"Sluit",()->c.cancel(null));
            h.text(loading,"Ik zoek alleen op deze telefoon.",16,LIGHT);
        }
        String name=Phone.requested(goal);
        if(name.isEmpty()){
            Goal simple=Goal.local(goal);
            if(simple!=null)name=simple.app;
        }
        String exact=watch||Live.thisPage(goal)?current:prior!=null||NoteRequest.needsScreen(goal)?null:Aliases.packages.get(Phone.key(name));
        load(turn,exact==null||exact.isEmpty()?null:exact);
    }
    private void load(int turn,String exact){
        lookup=PhoneApps.available(c,exact,items->{
            if(turn!=generation||c.mode!=(quick?VERIFY:CARD)||!c.stopReady())return;
            boolean list=Live.thisPage(goal);
            if(exact!=null&&!watch&&!list&&(items.size()!=1||LiveFast.parse(goal,items.get(0))==null)){
                load(turn,null);return;
            }
            lookup=null;partial=exact!=null;catalog=items;
            if(list){
                useCurrent();
                if(selected.isEmpty()){c.cancel("Open eerst een app met een lijst.");return;}
            }else if(watch)useCurrent();
            else{
                selected.addAll(Live.suggest(goal,items));
                if(NoteRequest.needsScreen(goal)){
                    selectNoteApps();
                }else{
                    if(selected.size()>1&&LiveFast.parse(goal,selected.get(0))!=null)
                        selected.subList(1,selected.size()).clear();
                    if(selected.isEmpty())useCurrent();
                }
            }
            if(quick){
                quick=false;
                if(!missing.isEmpty()){show();return;}
                LiveFast fast=local();
                if(fast!=null&&DirectAccess.ordinary(fast.app)){
                    String text=goal;
                    c.armDirect(fast.app.label,()->{
                        if(turn!=generation)return;
                        clear();c.live.direct(text,fast.app,fast);
                    });return;
                }
                if(schedule(turn,false))return;
                if(prior==null&&selected.isEmpty()&&!partial&&ModelLink.canAdvise()){
                    advise();return;
                }
            }
            show();
        });
    }
    private void selectNoteApps(){
        // Resolve sources on the phone. Do not silently substitute the
        // foreground app for an unavailable source or write there instead.
        Phone.Entry notes=Live.recommend("Notities",catalog);
        if(notes!=null)selected.remove(notes);
        if(NoteRequest.currentSource(goal)){
            Phone.Entry here=null;
            for(Phone.Entry e:catalog)if(e.pkg.equals(current)&&DirectAccess.ordinary(e))here=e;
            if(here!=null&&here!=notes){
                selected.remove(here);
                if(selected.size()<2)selected.add(0,here);
                else missing="de bronapps";
            }else missing="de bronapp";
        }
        if(selected.isEmpty())missing="de bronapp";
        if(notes==null||selected.size()>2)missing="Notities";
        else selected.add(notes);
    }
    private void requireNoteApps(){
        if(watch||!NoteRequest.needsScreen(goal))return;
        if(!selected.stream().anyMatch(a->NoteRequest.NOTES.equals(a.pkg)))missing="Notities";
        else if(selected.size()<2)missing="de bronapp";
    }
    private boolean allowedNow(DirectAccess access,boolean suggested){
        if(access==null||!fromBar||!c.direct()||!missing.isEmpty()||watch||calm)return false;
        if(prior!=null)return !vision&&c.allApps()&&selected.size()==1&&current.equals(selected.get(0).pkg)&&
            access.allows(goal,selected,catalog,current,true,true);
        if(suggested&&!c.allApps())return false;
        if(vision&&(!LiveImage.available(c)||!access.imagesAllowed(selected)&&!namedWindow(access)))return false;
        return access.allows(goal,selected,catalog,current,c.allApps(),suggested&&!vision);
    }
    private boolean namedWindow(DirectAccess access){
        return fromBar&&c.autoImage()&&prior==null&&!watch&&!calm&&missing.isEmpty()&&
            access!=null&&access.namedWindow(goal,selected,catalog);
    }
    // A recommendation is not consent. If images may be needed, offer
    // them at the start instead of interrupting halfway through the work.
    private boolean startProposal(int turn){
        if(!fromBar||selected.isEmpty()||!missing.isEmpty())return false;
        if(!c.allApps()&&!webCandidate())return false;
        return schedule(turn,true);
    }
    private boolean task(){
        return c.direct()&&!watch&&!calm&&missing.isEmpty()&&DirectAccess.task(goal,selected);
    }
    // A selected browser may need public sources even if the original
    // suggestion did not set vision. Offer the scope, do not infer consent.
    private boolean webCandidate(){
        return fromBar&&prior==null&&!watch&&!calm&&!Live.thisPage(goal)&&!LiveFast.searchTask(goal)
            &&!TextCommand.wantsDraft(goal)&&BrowserSearch.destination(selected)>=0;
    }
    private String taskSummary(){
        if(Live.ScrollGoal.parse(goal)!=null)return "Ik zoek de tekst door te scrollen. Ik open de regel niet. STOP breekt af.";
        if(Live.collection(goal))return "Ik bekijk de hele lijst als dat kan. Ik tik niets aan. STOP breekt af.";
        if(!Live.fullPage(goal)&&Live.pageQuestion(goal))return "Ik lees de geopende pagina. Ik mag hier scrollen, ik tik nergens op. STOP breekt af.";
        if(Live.fullPage(goal))return "Ik scrol naar het begin en lees de pagina van boven naar beneden. Ik tik nergens op. STOP breekt af.";
        int target=DirectAccess.draftTarget(goal,selected);
        return "Eén akkoord voor deze opdracht. Ik open herkenbare resultaten direct."+
            (target<0?"":" Ik mag in "+selected.get(target).label+" een leeg tekstvak invullen.")+
            (GoalInput.consequence(goal)?" Ik bereid het voor. De laatste bevestiging doe je zelf.":target<0?"":" Ik verstuur niets.")+" STOP breekt af.";
    }
    private void consent(boolean images){consent(images,false);}
    private void consent(boolean images,boolean webOffer){
        int ticket=++generation;
        StringBuilder names=new StringBuilder();
        for(Phone.Entry app:selected){
            if(names.length()>0)names.append("  ·  ");
            names.append(app.label);
        }
        vision=images;
        final boolean plan=images&&webCandidate()&&webOffer;
        LinearLayout a=h.card("Hele opdracht",images?"Deel + start":"Start",
            ()->{if(plan)planSearch(ticket,false);else acceptTask(ticket,images);},"Wijzig",this::edit);
        h.text(a,goal,17,Color.WHITE);
        h.text(a,names.toString(),16,MINT);
        h.text(a,taskSummary(),15,LIGHT);
        if(plan){
            h.text(a,"Codex maakt openbare zoektermen uit je vraag. Deel + start gebruikt de zoekfunctie van je browser. Met Deel + Google mag Codex ook rechtstreeks Google-resultaten in die browser openen.",14,MINT);
            h.button(h.row(a),"Deel + Google",false,()->planSearch(ticket,true));
        }
        h.text(a,images?"Codex krijgt je doel, appnamen, knoppen, resultaten en vensterbeelden. Ook privé-inhoud kan zichtbaar zijn.":
            "Codex krijgt je doel, appnamen, knoppen en resultaten. Geen schermbeelden.",14,images?0xffffd78c:LIGHT);
        LinearLayout row=h.row(a);
        if(images&&Live.readHere(goal)){
            DirectAccess access=ModelLink.approvals();
            if(fromBar&&prior==null&&c.allApps()&&access!=null&&access.allows(goal,selected,catalog,current,true,false)){
                h.button(row,"Deel + onthoud",false,()->{
                    if(ticket!=generation||c.mode!=CARD||!c.stopReady()||!task()||!vision||!c.allApps()||
                            access!=ModelLink.approvals()||!LiveImage.available(c)||!access.allows(goal,selected,catalog,current,true,false))return;
                    access.rememberImages(selected);acceptTask(ticket,true);
                });
                h.text(a,"Onthouden geldt ook voor andere beeldtaken in deze app tot STOP, scherm uit of ontkoppelen.",14,LIGHT);
            }
        }else if(images)h.button(row,"Start zonder beeld",false,()->{
            if(ticket!=generation||c.mode!=CARD||!c.stopReady()||!task())return;
            withoutImageButton=true;acceptTask(ticket,false);
        });
        h.button(row,"Opties",false,()->{if(ticket==generation)show();});
    }
    private void planSearch(int ticket,boolean google){
        if(ticket!=generation||c.mode!=CARD||!c.stopReady()||planning||!vision||!task()||!webCandidate())return;
        int turn=++generation;
        planning=true;
        LinearLayout a=h.card("Codex kiest zoektermen","Even…",null,"Stop",()->c.cancel("Gestopt"));
        h.text(a,"Alleen je opdracht wordt gebruikt. De browser is nog niet aangestuurd.",15,LIGHT);
        ModelLink.advise(goal,true,(result,error)->{
            if(turn!=generation||!planning)return;
            planning=false;
            if(c.mode!=CARD||!c.stopReady()||!task()||!vision||!webCandidate())return;
            if(result==null||!LiveImage.available(c)){
                c.cancel(error==null?"Het zoekplan is niet beschikbaar.":error);return;
            }
            BrowserSearch.Plan plan=BrowserSearch.Plan.from(goal,selected,result.publicQueries,google);
            if(plan==null){acceptTask(turn,true);return;}
            Phone.Entry[] apps=selected.toArray(new Phone.Entry[0]);
            String text=goal;boolean audio=read;
            c.live.calm(false);clear();
            c.live.startTask(text,apps,true,audio,null,plan,false);
        });
    }
    private void acceptTask(int ticket,boolean share){
        if(ticket!=generation||c.mode!=CARD||!c.stopReady())return;
        if(!task()||share&&!LiveImage.available(c)){vision=false;show();return;}
        vision=share;
        accepted(null);
    }
    private boolean schedule(int turn,boolean suggested){
        DirectAccess access=ModelLink.approvals();
        if(fromBar&&prior==null&&task()&&ModelLink.live()&&local()==null){
            boolean multi=selected.size()>1;
            boolean web=webCandidate()&&(suggested||Live.restricted(goal)||vision);
            if(web&&LiveImage.available(c)){
                consent(true,true);return true;
            }
            boolean needsImage=vision||multi||!Live.thisPage(goal)&&LiveFast.searchTask(goal)||Live.currentResult(goal)||Live.readHere(goal)||
                Live.restricted(goal)&&!GoalInput.consequence(goal)&&Live.multiStep(goal);
            boolean preapproved=needsImage&&access!=null&&c.allApps()&&
                (namedWindow(access)||access.imagesAllowed(selected)&&access.allows(goal,selected,catalog,current,true,false));
            if(preapproved&&(Live.currentResult(goal)||Live.readHere(goal))&&LiveImage.available(c))vision=true;
            if(TextCommand.wantsDraft(goal)||Live.restricted(goal)||needsImage&&!preapproved&&LiveImage.available(c)){
                consent(needsImage&&LiveImage.available(c));return true;
            }
        }
        if(!allowedNow(access,suggested))return false;
        String label=(vision?"Beeld · ":"")+selected.get(0).label;
        c.armDirect(label,()->{
            if(turn!=generation||!c.stopReady())return;
            if(access!=ModelLink.approvals()||!allowedNow(access,suggested)){
                if(suggested&&advisedVision)vision=LiveImage.available(c);
                show();return;
            }
            begin(null,namedWindow(access),false);
        });
        return true;
    }
    private void useCurrent(){
        for(Phone.Entry entry:catalog)if(entry.pkg.equals(current)){selected.add(entry);return;}
    }
    private void edit(){String draft=goal;Live.Prior earlier=prior;clear();h.liveEdit(draft,earlier);}
    private boolean rememberable(){
        return c.direct()&&!vision&&!watch&&prior==null&&!calm&&ModelLink.approvals()!=null;
    }
    private void accepted(LiveFast local){
        begin(local,false,local==null&&task());
    }
    private void begin(LiveFast local,boolean imageIfNeeded,boolean whole){
        if(selected.isEmpty())return;
        if(Live.thisPage(goal)&&(selected.size()!=1||!current.equals(selected.get(0).pkg))){
            c.cancel("Deze opdracht geldt alleen voor de geopende lijst.");return;
        }
        if(local==null&&!ModelLink.live()){show();return;}
        if(!watch&&Live.readHere(goal)&&!vision){
            if(LiveImage.available(c)&&task()){consent(true);return;}
            c.cancel("Voor deze pagina is vensterbeeld nodig. Ik heb geen beeld gedeeld.");return;
        }
        if(watch&&(selected.size()!=1||!current.equals(selected.get(0).pkg)))return;
        Phone.Entry[] approved=selected.toArray(new Phone.Entry[0]);
        String text=goal;boolean share=vision,observe=watch,audio=read;
        Live.Prior earlier=prior;
        boolean direct=local==null&&rememberable();
        boolean approvedView=local==null&&!whole&&share&&fromBar&&earlier==null&&task();
        boolean explicit=withoutImageButton&&!share;
        c.live.calm(calm);clear();
        if(whole)c.live.startTask(text,approved,share,audio,earlier,null,explicit);
        else if(approvedView)c.live.startNavigation(text,approved,audio);
        else if(direct)c.live.startApproved(text,approved,audio,imageIfNeeded);
        else c.live.start(text,approved,observe,share,audio,false,local,earlier);
    }
    private LiveFast local(){
        if(selected.size()!=1||watch||vision||prior!=null||Live.thisPage(goal)||NoteRequest.needsScreen(goal))return null;
        LiveFast quick=LiveFast.parse(goal,selected.get(0));
        return quick!=null&&(quick.query.isEmpty()||LiveScreen.searchable(c,quick.app.pkg,quick.query))?quick:null;
    }
    private void advise(){
        if(planning||watch||partial||prior!=null||(c.mode!=CARD&&c.mode!=VERIFY)||!c.stopReady())return;
        int turn=generation;
        planning=true;
        LinearLayout a=h.card("Codex maakt een voorstel","Even…",null,"Stop",()->c.cancel("Gestopt"));
        h.text(a,goal,18,Color.WHITE);
        h.text(a,"Er is nog geen app geopend. Je kunt altijd stoppen.",15,LIGHT);
        ModelLink.advise(goal,(result,error)->{
            if(turn!=generation||!planning)return;
            planning=false;
            if(c.mode!=CARD||!c.stopReady())return;
            if(result==null){show();c.hint(error==null?"Geen voorstel ontvangen.":error);return;}
            proposal=result.text;advisedVision=result.vision;
            selected.clear();vision=false;
            ArrayList<String> unresolved=new ArrayList<>();
            for(String name:result.apps){
                Phone.Entry entry=Live.recommend(name,catalog);
                if(entry==null)unresolved.add(name);
                else if(!selected.contains(entry))selected.add(entry);
            }
            missing=String.join(", ",unresolved);
            vision=fromBar&&advisedVision&&missing.isEmpty()&&!selected.isEmpty()&&LiveImage.available(c);
            if(startProposal(turn))return;
            show();
        });
    }
    private void options(){
        generation++;
        LinearLayout a=h.card("Opties","Klaar",this::show,"Wijzig",this::edit);
        LinearLayout mode=h.row(a);
        h.button(mode,"Bedienen",!watch,()->{if(watch)preview(goal,false,prior);});
        h.button(mode,"Meekijken",watch,()->{if(!watch)preview(goal,true,prior);});
        h.text(a,watch?"Ik geef uitleg zonder te tikken.":"Ik controleer na elke stap wat er veranderd is.",15,LIGHT);
        h.button(a,calm?"Tempo   ·   rustig":"Tempo   ·   snel",false,()->{calm=!calm;options();});
        h.button(a,read?"Voorlezen   ·   aan":"Voorlezen   ·   uit",false,()->{read=!read;options();});
        h.text(a,"Tot 100.000 acties per taak. Na 3 minuten zonder voortgang stopt de taak. Meekijken duurt maximaal 3 minuten. Modelvragen tellen mee voor je Codex-gebruik.",14,LIGHT);
    }
    private void show(){
        requireNoteApps();
        final int card=++generation;
        final LiveFast fast=local();
        final boolean whole=fast==null&&task(),images=vision;
        boolean link=fast==null&&!ModelLink.live();
        boolean start=missing.isEmpty()&&!selected.isEmpty()&&(!watch||selected.size()==1&&current.equals(selected.get(0).pkg));
        boolean suggest=fast==null&&!watch&&!partial&&prior==null&&proposal.isEmpty()&&ModelLink.canAdvise();
        boolean answer=!proposal.isEmpty()&&selected.isEmpty()&&missing.isEmpty();
        LinearLayout a=h.card(answer?"Codex":watch?"Meekijken":fast!=null?"Op je telefoon":"Voorstel",
            answer?"Sluit":link?"Termux":start?(vision?"Deel + start":"Start"):"Kies app",
            answer?()->c.cancel(null):link?()->{c.cancel(null);Speak.launch(c,"termux");}:start?()->{
                if(card!=generation||c.mode!=CARD||!c.stopReady())return;
                if(whole)acceptTask(card,images);
                else if(fast==null&&task())show();
                else accepted(fast);
            }:watch?null:this::picker,
            "Wijzig",this::edit);
        h.text(a,goal,18,Color.WHITE);
        if(link)h.text(a,"Koppel via AI → l in Termux. Je doel is nog niet gedeeld.",15,0xffffd78c);
        if(!missing.isEmpty()&&proposal.isEmpty())h.text(a,"Kies een app voor "+missing+".",15,0xffffd78c);
        if(!proposal.isEmpty()){
            h.text(a,proposal,16,LIGHT);
            if(answer){h.copyButton(a,proposal);h.button(a,"Zelf apps kiezen",false,this::picker);return;}
            if(!missing.isEmpty())h.text(a,"Kies een app voor "+missing+".",15,0xffffd78c);
            if(advisedVision&&!vision)h.text(a,"Vensterbeeld kan helpen en staat nog uit.",15,0xffffd78c);
        }
        if(whole&&start&&!link)h.text(a,taskSummary(),15,MINT);
        else if(!watch&&TextCommand.wantsDraft(goal))h.text(a,"Je keurt de tekst eerst goed. Ik verstuur niets.",15,MINT);
        if(prior!=null){
            h.text(a,"Bij Start gaat deze eerdere tekst mee",14,MINT);
            h.text(a,prior.goal+(prior.answer.isEmpty()?"":"\n"+prior.answer),15,LIGHT);
            h.button(a,"Zonder eerdere tekst",false,()->{prior=null;show();});
        }
        StringBuilder names=new StringBuilder();
        for(Phone.Entry e:selected){
            if(names.length()>0)names.append("\n");
            names.append(e.label).append("  ·  ").append(e.pkg);
        }
        if(names.length()>0)h.text(a,names.toString(),14,MINT);
        else if(watch)h.text(a,"Open de app waarin je hulp wilt en zeg ‘kijk mee’.",16,LIGHT);
        if(fast!=null){
            h.text(a,fast.preview()+" Geen modelvraag.",15,LIGHT);
            h.button(a,"Apps wijzigen",false,this::picker);return;
        }
        if(suggest&&!start){
            h.button(a,"Laat Codex plannen",true,this::advise);
            h.text(a,"Alleen je doel gaat naar Codex. Je controleert de apps vóór Start.",14,LIGHT);
            return;
        }
        if(start&&!link){
            h.text(a,vision?"Deel + start deelt je doel, appnamen, knoppen en beelden van dit venster met Codex. Ook privé-inhoud kan zichtbaar zijn.":
                "Start deelt je doel, appnamen, knoppen en stapresultaten met Codex. Geen schermbeelden.",14,vision?0xffffd78c:LIGHT);
            if(whole&&!c.allApps())h.text(a,"Dit akkoord geldt alleen voor deze opdracht.",14,MINT);
            DirectAccess access=ModelLink.approvals();
            if(fromBar&&vision&&!watch&&prior==null&&c.allApps()&&access!=null&&
                    access.allows(goal,selected,catalog,current,true,false)){
                int ticket=generation;
                h.button(a,"Deel + onthoud",false,()->{
                    if(ticket!=generation||!c.stopReady()||!vision||!c.allApps()||access!=ModelLink.approvals())return;
                    if(!access.allows(goal,selected,catalog,current,true,false)){show();return;}
                    access.rememberImages(selected);accepted(null);
                });
                h.text(a,"Ook bij nieuwe beeldtaken in deze apps tot STOP, scherm uit of ontkoppelen.",14,LIGHT);
            }
        }
        LinearLayout row=h.row(a);
        if(!watch&&start)h.button(row,"Apps wijzigen",false,this::picker);
        if(!link)h.button(row,vision?"Beeld aan":"Vensterbeeld",vision,()->{
            if(!vision&&!LiveImage.available(c)){c.hint("Vensterbeeld is niet beschikbaar.");return;}
            vision=!vision;show();
        });
        h.button(row,"Opties",false,this::options);
        if(suggest){
            h.button(a,"Laat Codex plannen",false,this::advise);
            h.text(a,"Voor een plan deel je alleen je doel.",14,LIGHT);
        }
    }
    private void toggle(Phone.Entry app){
        if(selected.contains(app))selected.remove(app);
        else if(selected.size()<3)selected.add(app);
        else c.hint("Kies maximaal drie apps.");
        vision=false;missing="";
    }
    private void picker(){
        generation++;
        if(partial){
            final int turn=generation;
            h.card("Apps kiezen","Even…",null,"Sluit",()->c.cancel(null));
            lookup=PhoneApps.all(c,items->{
                if(turn!=generation||c.mode!=CARD||!c.stopReady())return;
                lookup=null;partial=false;catalog=items;
                String first=selected.isEmpty()?"":selected.get(0).pkg;
                selected.clear();vision=false;
                for(Phone.Entry item:items)if(first.equals(item.pkg)){selected.add(item);break;}
                picker();
            });return;
        }
        c.layout(PICK_APPS);if(c.closing)return;
        LinearLayout a=h.pane();
        TextView title=h.text(a,"Apps kiezen",18,MINT);
        EditText filter=new EditText(c);c.input=filter;
        filter.setHint("Zoek op appnaam");filter.setTextColor(Color.WHITE);filter.setHintTextColor(LIGHT);
        filter.setTextSize(17);filter.setSingleLine(true);filter.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
        filter.setImportantForContentCapture(View.IMPORTANT_FOR_CONTENT_CAPTURE_NO);
        filter.setFilters(new InputFilter[]{new InputFilter.LengthFilter(70)});
        filter.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        filter.setImeOptions(EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING|EditorInfo.IME_FLAG_NO_EXTRACT_UI);
        a.addView(filter,new LinearLayout.LayoutParams(MATCH_PARENT,c.dp(55)));
        LinearLayout block=new LinearLayout(c);block.setOrientation(LinearLayout.VERTICAL);a.addView(block);
        class Page implements TextWatcher {
            int number;
            public void beforeTextChanged(CharSequence s,int start,int count,int after){}
            public void onTextChanged(CharSequence s,int start,int before,int count){}
            public void afterTextChanged(Editable s){number=0;display();}
            void display(){
                String q=Phone.key(filter.getText().toString());
                block.removeAllViews();title.setText("Apps kiezen  ·  "+selected.size()+"/3");
                ArrayList<Phone.Entry> results=new ArrayList<>(selected);
                for(Phone.Entry e:catalog)if(!selected.contains(e)&&(q.isEmpty()||e.labelKey.contains(q)||
                      e.appKey.contains(q)||e.pkg.equals(Aliases.packages.get(q))))results.add(e);
                if(number*6>=results.size())number=0;
                for(int i=number*6;i<Math.min(results.size(),number*6+6);i++){
                    Phone.Entry entry=results.get(i);int selectedIndex=selected.indexOf(entry);
                    h.button(block,selectedIndex<0?entry.label:(selectedIndex+1)+"  ·  "+entry.label,true,
                        ()->{toggle(entry);display();}).setAlpha(selectedIndex<0?.78f:1f);
                    h.text(block,entry.pkg,12,LIGHT);
                }
                if(results.size()>6){
                    LinearLayout nav=h.row(block);
                    if(number>0)h.button(nav,"Vorige",false,()->{number--;display();});
                    if((number+1)*6<results.size())h.button(nav,"Meer apps",false,()->{number++;display();});
                }
                if(results.isEmpty())h.text(block,"Geen geschikte app gevonden.",15,LIGHT);
            }
        }
        Page page=new Page();filter.addTextChangedListener(page);page.display();
        h.setHeader("Klaar",()->{if(!selected.isEmpty())missing="";show();},"Wis",()->filter.setText(""));
        filter.requestFocus();
        filter.postDelayed(()->{if(c.mode==PICK_APPS&&filter==c.input)
           c.getSystemService(InputMethodManager.class).showSoftInput(filter,InputMethodManager.SHOW_IMPLICIT);},150);
    }
}
