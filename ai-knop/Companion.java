package nl.lokaal.aiknop;

import android.content.*;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.os.*;
import android.speech.tts.TextToSpeech;
import android.speech.tts.Voice;
import android.text.*;
import android.view.*;
import android.view.accessibility.AccessibilityNodeInfo;
import android.view.inputmethod.*;
import android.widget.*;
import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Locale;
import static android.view.ViewGroup.LayoutParams.*;
import static nl.lokaal.aiknop.Controls.*;

/** The overlay is driven by the person at the screen. A plan returned by the
 * model is parsed independently, displayed, and requires a separate Start. */
final class Companion {
    private static final int LIGHT=Neon.FOG,INK=Neon.BLACK;
    private final Controls c;
    private final Handler tasks=new Handler(Looper.getMainLooper());
    private Runnable primary,secondary;
    private long earliest,speech,selection,revision;
    private EditText voiceField;
    private Frames attachment;
    private List<String> selectedLabels=Collections.emptyList();
    private void drop(){
        if(attachment!=null)attachment.clear();
        attachment=null;selectedLabels=Collections.emptyList();
    }
    private boolean modelUsed,follow,forceQuestion,liveInput,submitted;
    private Live.Prior earlier;
    boolean resultVisible;
    private boolean answering;
    private final NoteComposer notes=new NoteComposer();
    private String thread;
    void editorClosed(){ModelLink.textHint(this,false);}
    void endInline(){
        notes.clear();
        if(thread!=null){thread=null;ModelLink.stop();}
        answering=false;
    }
    private java.util.concurrent.Future<?> lookup;
    private TextToSpeech reader;
    private String speaking="";
    private boolean readerReady;
    Companion(Controls service){c=service;}
    private int dp(int n){return c.dp(n);}
    private String app(){
        if(c.targetPackage.equals(c.getPackageName()))return "AI-knop";
        try{return c.getPackageManager().getApplicationLabel(c.getPackageManager()
          .getApplicationInfo(c.targetPackage,0)).toString();}
        catch(Exception e){return c.targetPackage;}
    }
    void reset(){
        editorClosed();endInline();
        revision++;tasks.removeCallbacksAndMessages(null);
        cancelLookup();
        primary=secondary=null;
        voiceField=null;long id=speech;speech=0;Speak.dismiss(id);
        id=selection;selection=0;Pick.dismiss(id);drop();
        if(modelUsed)ModelLink.stop();
        modelUsed=follow=forceQuestion=liveInput=resultVisible=false;earlier=null;
        hush();
    }
    private void hush(){
        speaking="";
        if(reader!=null)reader.stop();
    }
    void destroy(){
        if(reader!=null){reader.shutdown();reader=null;}
    }
    boolean dictating(){return voiceField!=null;}
    void endDictation(){
        if(!dictating())return;
        long id=speech;speech=0;voiceField=null;Speak.dismiss(id);
    }
    boolean listening(long id){
        return id!=0&&id==speech&&!c.closing&&
            (dictating()?c.mode==WRITE&&c.input==voiceField:c.mode==LISTEN);
    }
    private void dictated(String words){
        EditText field=voiceField;voiceField=null;
        if(c.mode!=WRITE||field==null||field!=c.input||!c.stopReady()||!c.unlocked())return;
        String extra=words==null?"":words.trim();
        if("stop".equalsIgnoreCase(extra)){c.stopNow();return;}
        if(!extra.isEmpty()){
            int n=field.length();
            String space=n>0&&!Character.isWhitespace(field.getText().charAt(n-1))?" ":"";
            if(extra.length()>Brief.MAX-n-space.length())c.hint(Brief.LENGTH);
            else{field.append(space+extra);field.setSelection(field.length());}
        }else if(words!=null)c.hint("Geen spraak herkend.");
        focus(field);
    }
    private boolean ownHome(){return c.getPackageName().equals(c.targetPackage)&&!Practice.ready;}
    void setHeader(String one,Runnable onOne,String two,Runnable onTwo){
        c.first.setText(one);c.second.setText(two);
        c.first.setEnabled(onOne!=null);c.first.setAlpha(onOne==null?.55f:1f);
        c.second.setEnabled(onTwo!=null);c.second.setAlpha(onTwo==null?.55f:1f);
        earliest=SystemClock.uptimeMillis()+300;
        primary=onOne;secondary=onTwo;
    }
    void press(boolean first){
        if(!c.stopReady()||SystemClock.uptimeMillis()<earliest)return;
        Runnable action=first?primary:secondary;
        if(action!=null){hush();action.run();}
    }
    TextView text(LinearLayout area,String value,int size,int color){
        TextView t=new TextView(c);t.setText(value);t.setTextSize(size);t.setTextColor(color);
        t.setPadding(0,dp(4),0,dp(5));area.addView(t);
        return t;
    }
    LinearLayout pane(){
        FrameLayout shade=new FrameLayout(c);shade.setBackgroundColor(0x64030610);
        shade.setClickable(true);c.body.addView(shade,new FrameLayout.LayoutParams(MATCH_PARENT,MATCH_PARENT));
        ScrollView scroll=new ScrollView(c);
        scroll.setBackground(Neon.surface(c,Neon.PANEL,Neon.LINE,22));
        int width=c.barWidth;
        FrameLayout.LayoutParams lp=new FrameLayout.LayoutParams(width,WRAP_CONTENT,Gravity.BOTTOM|Gravity.CENTER_HORIZONTAL);
        lp.setMargins(0,dp(7),0,dp(7));shade.addView(scroll,lp);
        LinearLayout area=new LinearLayout(c);area.setOrientation(LinearLayout.VERTICAL);
        area.setPadding(dp(16),dp(10),dp(16),dp(16));scroll.addView(area);
        return area;
    }
    LinearLayout row(LinearLayout area){
        LinearLayout r=new LinearLayout(c);
        area.addView(r,new LinearLayout.LayoutParams(MATCH_PARENT,WRAP_CONTENT));
        return r;
    }
    TextView button(LinearLayout area,String label,boolean accent,Runnable click){
        TextView key=c.key(label,accent?MINT:MUTED,accent?INK:Color.WHITE);
        boolean horizontal=area.getOrientation()==LinearLayout.HORIZONTAL;
        LinearLayout.LayoutParams lp=horizontal?new LinearLayout.LayoutParams(0,dp(48),1):new LinearLayout.LayoutParams(MATCH_PARENT,dp(48));
        lp.setMargins(dp(2),dp(6),dp(2),0);key.setPadding(dp(6),0,dp(6),0);
        area.addView(key,lp);
        key.setFilterTouchesWhenObscured(true);
        key.setOnClickListener(v->{if(c.stopReady()&&v.isAttachedToWindow()&&v.isShown()){hush();click.run();}});
        return key;
    }
    LinearLayout card(String title,String first,Runnable main,String second,Runnable alt){
        resultVisible=false;c.layout(CARD);
        setHeader(first,main,second,alt);
        LinearLayout area=pane();
        text(area,title,19,MINT).setTypeface(Typeface.DEFAULT_BOLD);
        return area;
    }
    private void edit(){forceQuestion=false;write();}
    void askFromHome(){
        if(c.mode!=IDLE||Controls.busy())return;
        if(c.window(true)==null){c.hint("Sluit het toetsenbord en kies Vraag AI.");return;}
        c.clearPending();c.draft="";follow=false;forceQuestion=true;write();
    }
    void write(){
        resultVisible=false;hush();c.typed=true;c.layout(WRITE);if(c.closing)return;
        EditText field=new GlowInput(c,c::typingGlow);c.input=field;
        field.setHint(Recording.visible()?"● Film · typ je opdracht…":ModelLink.testActive()?"LOG · je opdracht…":earlier!=null||follow?"Vervolg…":forceQuestion?"Je vraag…":"Je opdracht…");
        field.setContentDescription("Vraag of opdracht aan AI-knop");
        field.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
        field.setImportantForContentCapture(View.IMPORTANT_FOR_CONTENT_CAPTURE_NO);
        field.setTextColor(Color.WHITE);field.setHintTextColor(Neon.FOG);
        field.setTextSize(16);field.setSingleLine(true);field.setGravity(Gravity.CENTER_VERTICAL);
        field.setBackground(Neon.surface(c,0xff10191f,0xff25383e,15));field.setPadding(dp(12),0,dp(7),0);
        GradientDrawable cursor=Neon.surface(c,MINT,0,1);cursor.setSize(dp(2),dp(22));field.setTextCursorDrawable(cursor);
        field.setInputType(InputType.TYPE_CLASS_TEXT|InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        field.setImeOptions(EditorInfo.IME_ACTION_GO|EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING|EditorInfo.IME_FLAG_NO_EXTRACT_UI|EditorInfo.IME_FLAG_NO_FULLSCREEN);
        field.setOnEditorActionListener((v,id,event)->{
            if(id!=EditorInfo.IME_ACTION_GO&&id!=EditorInfo.IME_ACTION_SEND&&id!=EditorInfo.IME_ACTION_DONE
                &&(event==null||event.getKeyCode()!=KeyEvent.KEYCODE_ENTER))return false;
            if((event==null||event.getAction()==KeyEvent.ACTION_DOWN&&event.getRepeatCount()==0)
                 &&c.mode==WRITE&&c.input==field&&c.stopReady())c.read();
            return true;
        });
        TextActions.prepare(field);
        field.addTextChangedListener(new android.text.TextWatcher(){
            public void beforeTextChanged(CharSequence s,int start,int count,int after){}
            public void onTextChanged(CharSequence s,int start,int before,int count){}
            public void afterTextChanged(android.text.Editable s){
                if(c.mode==WRITE&&c.input==field&&!answering&&!c.closing&&s.length()>0)
                    ModelLink.textHint(Companion.this,true);
            }
        });
        field.setText(c.draft);field.setSelection(field.length());
        c.header.addView(field,1,new LinearLayout.LayoutParams(0,MATCH_PARENT,1));
        ModelLink.textHint(this,true);
        focus(field);
    }
    void more(){
        if(c.live.asking())return;
        if(c.mode==WRITE&&c.input!=null)c.draft=c.input.getText().toString();
        else if(c.mode!=IDLE)return;
        LinearLayout a=card("Meer","Typen",this::write,"Sluit",()->c.cancel(null));
        if(earlier!=null||follow){
            if(earlier!=null)text(a,earlier.goal,16,Color.WHITE);
            button(a,"Zonder context",false,()->{earlier=null;follow=forceQuestion=false;write();});
        }else{
            LinearLayout row=row(a);
            button(row,"Tekst bewerken",false,()->openTools(null,false));
            button(row,"Teken",false,()->{
                if(c.window(true)==null){c.hint("Sluit eerst het toetsenbord.");return;}
                c.typed=false;c.draw();
            });
            LinearLayout extra=row(a);
            button(extra,"Foto of video",false,()->local("schermhulp"));
            button(extra,"Knoppen",false,()->local("welke knoppen"));
            LinearLayout direct=row(a);
            button(direct,"Vraag AI",false,()->{
                liveInput=false;forceQuestion=true;
                if(c.draft.trim().isEmpty())write();else preview(c.draft.trim());
            });
            button(direct,"Meekijken",false,()->liveGoal("Kijk mee "+c.draft));
            if(!c.draft.trim().isEmpty()){
                LinearLayout modes=row(a);
                button(modes,"Live",false,()->liveGoal(c.draft));
                button(modes,"Snelle taak",false,()->{liveInput=false;goal(c.draft);});
            }
            if(Practice.ready)button(a,"Tik en veeg 3 keer",false,()->local(Proposal.DEMO));
        }
        text(a,ModelLink.status(),14,LIGHT);
        if(!ModelLink.ready())button(a,"Open Termux   ·   AI → l",false,()->{c.cancel(null);Speak.launch(c,"termux");});
    }
    private void focus(EditText field){
        field.requestFocus();
        field.postDelayed(()->{if(c.input==field && c.mode==WRITE)c.getSystemService(InputMethodManager.class)
              .showSoftInput(field,InputMethodManager.SHOW_IMPLICIT);},130);
    }
    void listen(){
        if(!c.stopReady()||c.closing||speech!=0)return;
        // A microphone in a populated editor is dictation. Keep the current
        // text, inline thread and explicit choice intact, including on cancel.
        boolean append=c.mode==WRITE&&c.input!=null&&
            (c.input.length()>0||c.reply!=null||c.live.asking());
        if(append)voiceField=c.input;
        else if(c.mode==LIVE||c.mode==LIVE_PAUSE){
            if(c.mode==LIVE)c.live.pause("Spreek je wijziging in.");
            if(!c.live.paused())return;
        }else if(c.mode==TASK||c.mode==PAUSED){
            if(c.mode==TASK)c.task.pause();
            if(!c.task.active())return;
        }else if(c.mode==IDLE){
            if(!c.waitingText().isEmpty()){c.hint("Bekijk eerst het voorstel of tik op STOP.");return;}
            if(c.window(true,null,true)==null){c.hint("Open een gewone app.");return;}
            c.draft="";follow=false;
        }else if(c.mode==WRITE&&c.input!=null)c.draft=c.input.getText().toString();
        else return;
        c.typed=true;hush();
        long id=speech=SystemClock.elapsedRealtimeNanos();
        if(!append)c.layout(LISTEN);
        try{
            c.startActivity(new Intent(c,Speak.class).putExtra("speech",id)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_EXCLUDE_FROM_RECENTS));
            tasks.postDelayed(()->{
                if(!listening(id))return;
                if(dictating()){endDictation();c.hint("Spraak gestopt");}
                else c.cancel("Spraak gestopt");
            },50000);
        }catch(RuntimeException e){
            speech=0;
            if(dictating()){dictated("");return;}
            c.hint("Gebruik het tekstvak voor je vraag.");
            if(c.live.active())c.live.edit();else if(c.task.active())c.task.edit();else write();
        }
    }
    void recognized(long id,String speechText){
        if(!listening(id))return;
        speech=0;
        if(dictating()){dictated(speechText);return;}
        if(speechText==null){c.cancel(null);return;}
        if("stop".equalsIgnoreCase(speechText.trim())){c.cancel("Gestopt");return;}
        if(!c.live.active()&&!c.task.active()&&!follow&&!Live.menuSequence(speechText)&&TextCommand.parse(speechText)!=null){
            openTools(TextCommand.parse(speechText),false);return;
        }
        verify(node->{
            if(c.live.active()&&c.live.spoken(speechText))return;
            if(c.task.active()){
                if(c.task.spoken(speechText))return;
                follow=forceQuestion=false;
            }
            if(speechText.isEmpty()){write();c.hint("Geen spraakherkenning beschikbaar.");}
            else submit(speechText);
        });
    }
    interface Screen {void accept(AccessibilityNodeInfo root);}
    private void verify(Screen handler){
        c.layout(VERIFY);
        long turn=++revision;
        recheck(handler,turn,SystemClock.uptimeMillis()+1700);
    }
    private void recheck(Screen handler,long turn,long until){
        if(turn!=revision||c.mode!=VERIFY||c.closing)return;
        AccessibilityNodeInfo root=c.window(false);
        if(root!=null){handler.accept(root);return;}
        if(!c.stopReady()||SystemClock.uptimeMillis()>=until){
            c.cancel("Oorspronkelijk scherm niet meer zichtbaar. Probeer opnieuw.");return;
        }
        tasks.postDelayed(()->recheck(handler,turn,until),110);
    }
    private void local(String value){
        liveInput=follow=forceQuestion=false;route(value,false);
    }
    private void cancelLookup(){
        if(lookup!=null){lookup.cancel(true);lookup=null;}
    }
    void editGoal(){follow=forceQuestion=false;write();}
    void goal(String value){
        if(special(value))return;
        String s=value==null?"":value.trim().replaceAll("\\s+"," ").replaceFirst("(?iu)^taak ","");
        if(!Assistant.clean(s,350)){problem("Typ eerst je doel, bijvoorbeeld ‘zoek op YouTube naar origami’.");return;}
        if(s.matches("(?iu)^(?:stop|annuleer|stoppen|laat maar)[.!]?$")){c.cancel("Gestopt");return;}
        c.draft=s;c.typed=true;c.command="";c.nextApp=null;c.plan.clear();
        follow=forceQuestion=false;drop();
        if(!Goal.permitted(s)){
            LinearLayout a=card("Jij neemt het over","Wijzig",this::editGoal,"Sluiten",()->c.cancel(null));
            text(a,"Ik voer geen betalingen, accountwijzigingen of andere gevoelige stappen uit. Er is niets gedeeld.",17,LIGHT);return;
        }
        Goal g=Goal.local(s);
        if(g!=null){resolveGoal(g);return;}
        if(!Phone.requested(s).isEmpty()||!Phone.navigation(s).isEmpty()||!Commands.parse(s).isEmpty()
                ||s.matches("(?iu)^(?:tik|klik|veeg|swipe|scroll|druk|tap) .+")){
            route(s,false);return;
        }
        planConsent(s);
    }
    private void planConsent(String original){
        if(!ModelLink.ready()){
            LinearLayout a=card("Koppel voor een AI-plan","Wijzig",this::editGoal,"Sluiten",()->c.cancel(null));
            text(a,"Kies in Termux AI → L. Een directe zoekopdracht werkt ook zonder koppeling.",17,LIGHT);
            button(a,"Open Termux",true,()->local("open Termux"));return;
        }
        LinearLayout a=card("Plan met Codex","Stuur",()->planWithModel(original),"Wijzig",this::editGoal);
        text(a,original,19,Color.WHITE);
        text(a,"Alleen deze zin gaat via Termux naar Codex. Je scherm en applijst blijven lokaal. Je controleert het plan voor Start.",16,LIGHT);
    }
    private void planWithModel(String original){
        long turn=++revision;modelUsed=true;
        LinearLayout a=card("Codex maakt een plan","Even…",null,"Annuleer",()->c.cancel("Gestopt"));
        text(a,original,17,LIGHT);
        ModelLink.plan(original,(result,error)->{
            if(turn!=revision||c.mode!=CARD||!c.stopReady()||c.closing)return;
            if(result!=null&&result.plan!=null){resolveGoal(result.plan);return;}
            LinearLayout fail=card("Geen uitvoerbaar plan","Wijzig",this::editGoal,"Sluiten",()->c.cancel(null));
            text(fail,result==null?error:result.text,17,LIGHT);
            text(fail,"Probeer ‘zoek op YouTube naar origami’ of ‘vind de knop Help’.",16,Color.WHITE);
        });
    }
    private void resolveGoal(Goal g){
        if(g.app.isEmpty()){previewGoal(g,null);return;}
        cancelLookup();long turn=++revision;
        LinearLayout wait=card("App zoeken","Even…",null,"Annuleer",()->c.cancel(null));
        text(wait,g.app,18,Color.WHITE);
        lookup=PhoneApps.find(c,g.app,matches->{
            if(turn!=revision||c.mode!=CARD||!c.stopReady()||c.closing)return;
            lookup=null;
            if(matches.one()){previewGoal(g,matches.all.get(0));return;}
            LinearLayout area=card(matches.all.isEmpty()?"Geen app gevonden":"Kies de doelapp",
                    "Wijzig",this::editGoal,"Sluiten",()->c.cancel(null));
            text(area,g.app,17,LIGHT);
            int n=0;
            for(Phone.Entry item:matches.all){
                if(n++==8)break;
                button(area,item.label,true,()->previewGoal(g,item));text(area,item.pkg,14,LIGHT);
            }
        });
    }
    private void previewGoal(Goal g,Phone.Entry item){
        String pkg=item==null?c.targetPackage:item.pkg;
        if(Goal.sensitive(pkg)||!Controls.allowed(pkg)||(item==null&&ownHome())||
                (item!=null&&Goal.sensitive(item.label))){
            LinearLayout a=card("Kies een doelapp","Wijzig",this::editGoal,"Sluiten",()->c.cancel(null));
            text(a,"Noem een gewone app in je opdracht of open die app en gebruik daar Praat of Tekst.",17,LIGHT);return;
        }
        LinearLayout a=card("Jouw taak","Start",()->c.task.start(g,item),"Wijzig",this::editGoal);
        text(a,g.original,19,Color.WHITE);
        text(a,(item==null?app():item.label)+"  ·  "+pkg,15,MINT);
        if(item!=null&&!pkg.equals(c.targetPackage))text(a,"Open "+item.label+".",17,Color.WHITE);
        text(a,g.description(),17,Color.WHITE);
        text(a,"De aanwijzer volgt de knop. Praat pauzeert om bij te sturen. STOP wist de taak.",15,LIGHT);
        if(g.action.equals("search"))text(a,"De gekozen app kan je zoekterm verwerken. Soms moet je zelf op Zoeken tikken.",15,LIGHT);
        if(ModelLink.ready()&&!modelUsed)button(a,"Plan met Codex",false,()->planConsent(g.original));
    }
    private void chooseApp(Phone.Entry item){
        if(!c.stopReady()||c.closing)return;
        c.nextApp=item;c.command="app";c.review();
    }
    private void searchApps(String name){
        cancelLookup();
        long turn=++revision;
        final boolean direct=submitted;
        if(direct)c.preparing("App zoeken");
        else{
            LinearLayout wait=card("App zoeken","Even…",null,"Annuleer",()->c.cancel(null));
            text(wait,name,18,Color.WHITE);
        }
        lookup=PhoneApps.find(c,name,matches->{
            if(turn!=revision||c.mode!=(direct?VERIFY:CARD)||!c.stopReady()||c.closing)return;
            lookup=null;
            if(matches.one()){
                Phone.Entry app=matches.all.get(0);
                String goal="Open "+name;
                LiveFast fast=direct&&DirectAccess.ordinary(app)?LiveFast.parse(goal,app):null;
                if(fast!=null&&fast.query.isEmpty()){
                    c.armDirect(app.label,()->c.live.direct(goal,app,fast));return;
                }
                chooseApp(app);return;
            }
            LinearLayout area=card(matches.all.isEmpty()?"App niet gevonden":"Welke app bedoel je?",
                    "Wijzig",this::edit,"Sluiten",()->c.cancel(null));
            if(matches.all.isEmpty()){
                text(area,"Typ de naam onder het appicoon. In Termux kun je ook AI → o kiezen en ‘apps’ typen.",17,LIGHT);
                button(area,"Termux",true,()->local("open Termux"));
                return;
            }
            if(matches.all.size()>8)text(area,"De eerste acht resultaten staan hier. Typ meer letters om te filteren.",15,LIGHT);
            int n=0;
            for(Phone.Entry item:matches.all){
                if(n++==8)break;
                button(area,item.label,true,()->chooseApp(item));
                text(area,item.pkg,14,LIGHT);
            }
        });
    }
    // This entry point is used only by the actual IME, arrow and microphone.
    // A Termux handoff, model result or a programmatic shortcut never calls it.
    void submit(String value){
        String normalized=value==null?"":value.trim().replaceAll("\\s+"," ");
        boolean command=!follow&&!forceQuestion&&earlier==null&&attachment==null&&
            !c.live.asking()&&!c.task.active()&&!answering;
        String s=command?Live.addressed(normalized):normalized;
        if(s.matches("(?iu)^(?:stop|stoppen|annuleer|laat maar)[.!]?$")){c.stopNow();return;}
        if(s.length()>Live.MAX_GOAL){problem(Brief.LENGTH);return;}
        if(c.live.asking()){
            if(!c.live.answer(s))problem("Kies kort, zonder codes of privégegevens.");
            return;
        }
        if(s.equalsIgnoreCase("beeld uit")){
            c.getSharedPreferences("controls",0).edit().putBoolean("autoImage",false).apply();
            ModelLink.forgetImages();c.cancel("Automatisch meekijken uit");return;
        }
        if(answering){c.hint("Even wachten op het antwoord of tik op STOP.");return;}
        if(attachment==null&&!c.live.active()&&MenuStore.command(c,s)){
            c.cancel(s.equalsIgnoreCase("routes aan")?"Routegeheugen aan":
                s.equalsIgnoreCase("routes uit")?"Routes gewist en uitgeschakeld":"Routes gewist");return;
        }
        int history=RunSignals.command(s);
        if(history!=0&&attachment==null&&!c.live.active()){
            if(!ModelLink.live()){c.hint("Open in Termux ai logs of koppel met AI → l.");return;}
            liveInput=forceQuestion=follow=false;earlier=null;notes.clear();
            chat(s,null,null,history);return;
        }
        if(earlier!=null&&liveInput&&!forceQuestion&&!follow&&attachment==null&&c.allApps()){
            submitted=true;
            try{liveGoal(s);}finally{submitted=false;}
            return;
        }
        // Give open-ended work to the same planner as a short question.
        // Never infer an app from a word buried in a long list of constraints.
        if(!liveInput&&!forceQuestion&&!follow&&earlier==null&&attachment==null&&
           c.direct()&&ModelLink.live()&&!Live.readHere(s)&&GoalInput.planFirst(s)){
            String local=GoalInput.localReason(s);
            if(!local.isEmpty()){problem(local);return;}
            chat(s,null,null);return;
        }
        String takeover=DialogSize.controlGoal(s);
        if(takeover==null&&!forceQuestion&&!follow&&earlier==null&&attachment==null&&
           (NoteRequest.needsScreen(s)||GoalInput.fromBar(s))){
            if(!c.direct()){liveGoal(s);return;}
            takeover=s;
        }
        if(takeover==null&&command&&c.direct()&&ModelLink.live()&&Live.menuSequence(s)&&
           !Live.guideOnly(s)&&!Live.restricted(s)&&!TextCommand.wantsDraft(s))takeover=s;
        if(takeover==null&&!forceQuestion&&!follow&&Live.thisPage(s)){
            if(!c.direct()&&ModelLink.live()&&attachment==null&&earlier==null){liveGoal(s);return;}
            takeover=s;
        }
        if(takeover==null&&ModelLink.live()&&!liveInput&&!forceQuestion&&!follow&&
           s.matches("(?iu)^(?:open|ga naar|navigeer naar) .*(?:[.,] | en )stop (?:zodra|als|wanneer) .+"))takeover=s;
        if(takeover==null&&s.length()>350&&ModelLink.live()&&!liveInput&&!forceQuestion&&!follow&&
           s.matches("(?iu)^(?:open|zoek|vind|vergelijk|controleer|navigeer|ga naar|kies|toon)\\b.*")&&
           Live.multiStep(s))takeover=s;
        if(takeover==null&&c.direct()&&!forceQuestion&&!follow&&earlier==null&&attachment==null&&
           ModelLink.live()&&LiveFast.searchTask(s))takeover=s;
        if(takeover!=null&&c.direct()&&earlier==null&&attachment==null&&!Live.guideOnly(takeover)){
            String local=GoalInput.localReason(takeover);
            if(!local.isEmpty()){problem(local);return;}
            if(!ModelLink.live()){c.hint("Koppel Codex in Termux met AI → l. Je opdracht blijft staan.");return;}
            endInline();forceQuestion=follow=liveInput=false;
            c.draft=takeover;c.typed=true;
            c.livePanel.request(takeover);return;
        }
        if(c.direct()&&earlier==null&&attachment==null&&notes.handles(s)){
            liveInput=forceQuestion=follow=false;chat(s,null,null);return;
        }
        notes.clear();
        if(c.reply!=null&&c.reply.next(s))return;
        if(c.direct()&&!forceQuestion&&!follow&&earlier==null&&attachment==null&&ModelLink.photos()){
            String topic=PhotoRequest.topic(s);
            if(topic!=null){liveInput=false;chat(s,topic,new ArrayList<>());return;}
        }
        if(c.direct()&&!liveInput&&!forceQuestion&&!follow&&earlier==null&&attachment==null&&
           DialogSize.conversation(s,thread!=null)&&TextCommand.parse(s)==null&&PhotoRequest.topic(s)==null){
            chat(s,null,null);return;
        }
        if(thread!=null&&!s.isEmpty())endInline();
        submitted=c.direct()&&!forceQuestion&&!follow&&earlier==null;
        try{route(s.equals(normalized)?value:s,false);}finally{submitted=false;}
    }
    private void chat(String s,String topic,ArrayList<String> skip){
        chat(s,topic,skip,0);
    }
    private void chat(String s,String topic,ArrayList<String> skip,int history){
        if(!Assistant.clean(s,Live.MAX_GOAL)){problem(GoalInput.localReason(s));return;}
        if(c.mode!=WRITE||c.input==null){c.draft="";write();}
        if(c.mode!=WRITE||c.input==null||c.closing)return;
        makeReplyBox();
        if(thread==null&&history==0)thread=java.util.UUID.randomUUID().toString().replace("-","");
        ReplyBox panel=c.reply;
        EditText field=c.input;
        c.draft="";field.setText("");field.setHint(Recording.visible()?"● Film · typ verder…":"Typ verder…");
        c.first.setAlpha(.5f);c.second.setEnabled(false);answering=true;
        if(history!=0){
            panel.show("Lokale taakmeting…",0,16);
            ModelLink.history(history,(r,error)->{
                if(c.mode!=WRITE||c.reply!=panel||c.input!=field||c.closing)return;
                answering=false;c.first.setAlpha(1f);c.second.setEnabled(true);
                panel.show(r==null?error:r.text,0,16);
            });
            return;
        }
        if(c.direct()&&notes.handles(s)){
            notes.send(c,s,panel,field,new NoteComposer.Host(){
                public boolean present(){return c.mode==WRITE&&c.reply==panel&&c.input==field&&!c.closing;}
                public boolean foreground(){return present()&&c.stopReady()&&c.direct();}
                public void done(boolean opened){
                    if(!present())return;
                    answering=false;c.first.setAlpha(1f);c.second.setEnabled(true);
                    if(opened)c.cancel("Tekst aan Samsung Notes doorgegeven");
                }
            });
            return;
        }
        if(topic!=null){
            panel.show(PhotoRequest.art(topic)?"Ik zoek in de museumcollectie…":"Afbeelding zoeken…",0,16);
            ModelLink.photo(topic,skip,thread,(card,error)->{
                if(c.mode!=WRITE||c.reply!=panel||c.input!=field||c.closing)return;
                answering=false;c.first.setAlpha(1f);c.second.setEnabled(true);
                if(card==null){
                    if(field.length()==0){field.setText(s);field.setSelection(s.length());}
                    panel.show(error,0,16);return;
                }
                skip.add(card.id);
                panel.picture(card,skip.size()>=8?null:()->{
                    if(c.reply!=panel||c.input!=field||answering||!c.stopReady())return;
                    if(field.length()>0&&!PhotoRequest.another(field.getText().toString().trim())){
                        c.hint("Je tekst blijft staan. Druk op Ga om te versturen.");return;
                    }
                    chat(s,topic,skip);
                });
            });
            return;
        }
        panel.show("Even denken…",0,16);
        boolean route=c.direct()&&ModelLink.live()&&GoalInput.allowed(s);
        ModelLink.chat(s,thread,route,(r,error)->{
            if(c.mode!=WRITE||c.reply!=panel||c.input!=field||c.closing)return;
            answering=false;c.first.setAlpha(1f);c.second.setEnabled(true);
            if(route&&r!=null&&!r.apps.isEmpty()&&field.length()==0&&c.stopReady()){
                c.livePanel.offer(s,r);return;
            }
            if(r==null&&field.length()==0){field.setText(s);field.setSelection(s.length());}
            panel.show(r==null?error:r.text,r==null?0:r.rows,r==null?16:r.font);
        });
    }
    void route(String value,boolean askAI){
        if(!askAI&&!forceQuestion&&!follow&&earlier==null&&special(value))return;
        String source=value==null?"":value.trim().replaceAll("\\s+"," ");
        if(!Assistant.clean(source,Live.MAX_GOAL)){problem(GoalInput.localReason(source));return;}
        if(source.matches("(?iu)^(?:stop|annuleer|stoppen|laat maar)[.!]?$")){c.cancel("Gestopt");return;}
        c.draft=source;c.typed=true;c.command="";c.plan.clear();c.nextApp=null;
        if(askAI||forceQuestion||follow){liveInput=false;preview(source);return;}
        try{
            if(liveInput||source.matches("(?iu)^(?:live|kijk mee|help live)(?:[, ]+.*)?$")){
                liveGoal(source);return;
            }
            boolean flexible=!askAI&&!follow&&!forceQuestion&&ModelLink.live()&&source.length()<=Live.MAX_GOAL&&
                !source.matches("(?iu)^(?:vraag (?:aan )?(?:ai|codex)|vraagje|leg uit|taak)\\b.*");
            if(flexible&&(Live.multiStep(source)||TextCommand.wantsDraft(source)||Live.guideOnly(source))&&
                !source.matches("(?iu)^(?:tik|klik|druk|tap|veeg|swipe|scroll)\\s+.+")){
                if(submitted&&source.length()<=350&&Live.multiStep(source)&&!Live.guideOnly(source)&&!TextCommand.wantsDraft(source)&&
                   !Live.restricted(source)){
                    c.livePanel.named(source,()->chat(source,null,null));return;
                }
                liveGoal(source);return;
            }
            Goal simple=!askAI&&!follow&&!forceQuestion?Goal.local(source):null;
            if(source.matches("(?iu)^taak .+")||simple!=null){
                if(simple!=null&&(flexible||submitted&&!simple.app.isEmpty()&&"search".equals(simple.action)))liveGoal(source);
                else goal(source);
                return;
            }
            String name=Phone.requested(source),navigation=Phone.navigation(source);
            if(!navigation.isEmpty()){
                follow=forceQuestion=false;drop();c.command=navigation;c.runOrReview(submitted);return;
            }
            if(!name.isEmpty()){
                follow=forceQuestion=false;drop();
                String known=Commands.parse(name);
                if(!known.isEmpty()){c.command=known;c.runOrReview(submitted);return;}
                searchApps(name);return;
            }
            if(!askAI&&!follow&&!forceQuestion&&Commands.parse(source).isEmpty()&&Aliases.packages.containsKey(Phone.key(source))){
                searchApps(source);return;
            }
            if(source.matches("(?iu)^(?:tik|klik|druk|tap|veeg|swipe|scroll)\\s+.+")){
                Assistant.Request movement=Assistant.parse(source);
                if(movement.kind==Assistant.Kind.MOVE){askAI=forceQuestion=follow=false;drop();}
            }
            Assistant.Request request=askAI||follow||forceQuestion
                ?new Assistant.Request(Assistant.Kind.QUESTION,source):Assistant.parse(source);
            forceQuestion=false;
            switch(request.kind){
                case STOP:c.cancel("Gestopt");return;
                case ACTION:c.command=request.text;c.runOrReview(submitted);return;
                case MOVE:
                    if(ownHome()){problem("Kies Zelf oefenen of open de app die je wilt bedienen.");return;}
                    c.draft=request.text;c.plan.addAll(Moves.parse(request.text));c.runOrReview(submitted);return;
                case GUIDE:verify(this::guide);return;
                case POINT:verify(node->point(node,request.text));return;
                case QUESTION:
                    if(submitted&&ModelLink.live()&&GoalInput.allowed(source))chat(source,null,null);
                    else if(flexible)liveGoal(source);else preview(request.text);
                    return;
            }
        }catch(IllegalArgumentException ex){
            // Preserve a free-form question even if its first word looks like a gesture.
            if(ModelLink.ready()){preview(source);return;}
            problem(ex.getMessage());
        }
    }
    private void makeReplyBox(){
        if(c.reply==null){
            c.reply=new ReplyBox(c,()->c.dock.apply(false));
            c.body.addView(c.reply,new FrameLayout.LayoutParams(MATCH_PARENT,MATCH_PARENT));
            c.root.bringChildToFront(c.header);
        }
        c.reply.editWith(c.input);
    }
    private void problem(String message){
        if(c.input==null)write();
        if(c.mode==WRITE&&c.input!=null&&!c.closing){
            makeReplyBox();c.reply.show(message,0,16);
        }
    }
    void copyButton(LinearLayout area,String value){
        button(area,"Kopieer",false,()->TextActions.copy(area,value));
    }
    private List<String> navigation(AccessibilityNodeInfo root){
        if(root==null || ownHome())return Collections.emptyList();
        Assistant.Choices names=new Assistant.Choices();
        ArrayDeque<AccessibilityNodeInfo> q=new ArrayDeque<>();q.add(root);
        Rect b=new Rect();int seen=0;
        long until=SystemClock.uptimeMillis()+180;
        try{
            while(!q.isEmpty() && seen++<110 && SystemClock.uptimeMillis()<until){
                AccessibilityNodeInfo n=q.removeFirst();
                if(n.isPassword()||n.isEditable()||n.getWindowId()!=c.targetId)continue;
                if(n.isClickable()&&n.isEnabled()&&n.isVisibleToUser()){
                    n.getBoundsInScreen(b);
                    if(!b.isEmpty()&&c.field.contains(b.centerX(),b.centerY())){
                        String text=Assistant.label(n.getText());
                        if(text==null)text=Assistant.label(n.getContentDescription());
                        names.add(text,b.centerX(),b.centerY());
                    }
                }
                for(int i=0;i<Math.min(n.getChildCount(),32)&&q.size()<90;i++){
                    if(SystemClock.uptimeMillis()>=until)break;
                    AccessibilityNodeInfo child=n.getChild(i);if(child!=null)q.add(child);
                }
            }
        }catch(RuntimeException e){return Collections.emptyList();}
        return names.list();
    }
    private void guide(AccessibilityNodeInfo node){
        List<String> labels=navigation(node);
        LinearLayout area=card("Knoppen  ·  "+app(),"Vraag AI",()->{c.draft="Wat kan ik hier doen?";preview(c.draft);},
             "Terug",()->{c.draft="";edit();});
        text(area,labels.isEmpty()?"Geen bekende navigatieknoppen gevonden. Vraag waar een specifieke knop zit.":"Kies een knop om hem aan te wijzen. Er wordt nog niets aangetikt.",16,LIGHT);
        for(String name:labels)button(area,name,false,()->verify(root->point(root,name)));
    }
    boolean choosing(long id){return id!=0&&id==selection&&c.mode==LISTEN&&!c.closing;}
    private void choose(List<String> labels){
        long id=selection=SystemClock.elapsedRealtimeNanos();selectedLabels=labels;
        c.layout(LISTEN);c.first.setText("Kiezen…");
        try{
            c.startActivity(new Intent(c,Pick.class).putExtra("attachment",id)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK|Intent.FLAG_ACTIVITY_EXCLUDE_FROM_RECENTS));
            tasks.postDelayed(()->{if(choosing(id))c.cancel("Kiezen gestopt");},90000);
        }catch(RuntimeException e){selection=0;c.cancel("Kiezen is niet beschikbaar.");}
    }
    void chosen(long id,Frames frames,String error){
        if(!choosing(id)){if(frames!=null)frames.clear();return;}
        selection=0;
        List<String> previous=selectedLabels;
        drop();attachment=frames;
        verify(node->{
            if(error!=null)c.hint(error);
            showQuestion(c.draft,previous,false);
        });
    }
    private void preview(String question){
        c.draft=question;forceQuestion=true;
        if(!ModelLink.ready()){
            LinearLayout area=card("Codex koppelen","Termux",()->{c.cancel(null);Speak.launch(c,"termux");},"Wijzig",this::write);
            text(area,"Tik in een Termux-shell op AI en kies L. Of typ  ai live  en druk op Enter.",17,Color.WHITE);
            text(area,"Je vraag is nog niet verstuurd. Je kunt ook meteen ChatGPT openen.",15,LIGHT);
            button(area,"ChatGPT openen",false,()->{c.cancel(null);Speak.launch(c,"chat");});
            return;
        }
        showQuestion(question,Collections.emptyList(),false);
    }
    private void showQuestion(String question,List<String> labels,boolean checked){
        LinearLayout area=card("Naar Codex","Stuur",()->send(question,labels),"Wijzig",()->{drop();write();});
        text(area,question,20,Color.WHITE);
        if(!follow&&attachment==null&&labels.isEmpty()&&Goal.permitted(question))
            button(area,"Maak hier een taak van",false,()->goal(question));
        if(follow)text(area,"Je vorige vraag en het antwoord gaan mee.",15,LIGHT);
        if(!labels.isEmpty()){
            text(area,"Ook delen  ·  "+String.join("  ·  ",labels),16,MINT);
            button(area,"Knopnamen weglaten",false,()->showQuestion(question,Collections.emptyList(),false));
        }else if(!ownHome()){
            if(checked)text(area,"Geen bekende knopnamen gevonden.",15,LIGHT);
            else button(area,"Voeg zichtbare knopnamen toe",false,()->verify(root->showQuestion(question,navigation(root),true)));
        }
        if(attachment==null)button(area,"Voeg screenshot, foto of video toe",false,()->choose(labels));
        else{
            text(area,attachment.title(),15,MINT);
            LinearLayout strip=row(area);
            for(Bitmap thumb:attachment.thumbs){
                ImageView image=new ImageView(c);image.setImageBitmap(thumb);
                image.setScaleType(ImageView.ScaleType.FIT_CENTER);
                image.setContentDescription("Voorbeeld van gekozen beeld");
                strip.addView(image,new LinearLayout.LayoutParams(0,dp(144),1));
            }
            button(area,"Verwijder beelden",false,()->{drop();showQuestion(question,labels,false);});
        }
        text(area,"Via Termux naar Codex. Controleer de inhoud en deel geen privégegevens.",14,LIGHT);
        button(area,"Stuur naar Codex",true,()->{if(SystemClock.uptimeMillis()>=earliest)send(question,labels);});
    }
    private void send(String question,List<String> labels){
        if(c.mode!=CARD||!c.stopReady())return;
        // Reconfirm the original window after the keyboard has gone away.
        verify(root->{
            if(!labels.isEmpty()&&!navigation(root).containsAll(labels)){
                c.hint("Het scherm veranderde. Controleer de knopnamen opnieuw.");
                showQuestion(question,Collections.emptyList(),false);return;
            }
            final long turn=++revision;
            modelUsed=true;
            LinearLayout area=card("Codex","Bezig…",null,"Annuleer",()->c.cancel("Vraag gestopt"));
            text(area,question,18,Color.WHITE);
            ProgressBar bar=new ProgressBar(c,null,android.R.attr.progressBarStyleHorizontal);
            bar.setIndeterminate(true);
            area.addView(bar,new LinearLayout.LayoutParams(MATCH_PARENT,dp(14)));
            text(area,"STOP sluit de vraag. Een al verstuurde vraag kun je niet terughalen.",14,LIGHT);
            ModelLink.ask(question,labels,follow,attachment,(result,error)->{
                if(turn!=revision||c.mode!=CARD||!c.stopReady())return;
                if(result==null){
                    LinearLayout fail=card("Geen antwoord","Wijzig",this::write,"Sluiten",()->c.cancel(null));
                    text(fail,error,16,LIGHT);follow=false;return;
                }
                // Never show suggestions over a different application.
                verify(node->answer(result));
            });
            drop();
        });
    }
    private void answer(LinkFrame.Result result){
        follow=false;forceQuestion=false;
        LinearLayout area=card("Codex  ·  antwoord","Vraag door",()->{
            follow=true;forceQuestion=true;c.draft="";write();
        },"Klaar",()->c.cancel(null));
        TextView message=text(area,result.text,18,Color.WHITE);
        message.setTextIsSelectable(true);copyButton(area,result.text);
        message.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        if(!ownHome()){
            if("point".equals(result.action)){
                button(area,"Wijs ‘"+result.name+"’ aan",true,()->verify(root->point(root,result.name)));
            }else if("up".equals(result.action)||"down".equals(result.action)){
                String direction=result.action.equals("up")?"omhoog":"omlaag";
                button(area,"Bekijk voorstel  ·  scroll "+direction,true,()->route("scroll "+direction,false));
            }
        }
        LinearLayout actions=row(area);
        button(actions,"Lees voor",false,()->readOut(result.text));
        button(actions,"Andere vraag",false,()->{ModelLink.stop();c.draft="";edit();});
        text(area,"Er is geen actie uitgevoerd. Controleer elk voorstel zelf.",14,LIGHT);
    }
    private boolean special(String input){
        if(input==null||earlier!=null||follow||attachment!=null)return false;
        TextCommand cmd=TextCommand.parse(input);
        if(cmd!=null){openTools(cmd,false);return true;}
        String topic=PhotoRequest.topic(input);
        if(topic==null)return false;
        c.draft=input.trim();liveInput=follow=forceQuestion=false;drop();hush();
        if(modelUsed){ModelLink.stop();modelUsed=false;}
        if(!ModelLink.photos()){
            LinearLayout a=card("Foto zoeken","Termux",()->{c.cancel(null);Speak.launch(c,"termux");},"Sluit",()->c.cancel(null));
            text(a,"Koppel via AI → l in Termux. Geef daarna je foto-opdracht opnieuw.",16,LIGHT);return true;
        }
        LinearLayout a=card("Openbare afbeelding","Zoek",()->findPhoto(topic,new ArrayList<>()),"Wijzig",this::edit);
        text(a,topic,23,Color.WHITE);
        text(a,PhotoRequest.art(topic)?"Ik zoek in de museumcollectie en zo nodig bij Wikimedia.":"Ik zoek bij Wikipedia en Wikimedia Commons, zo nodig ook bij Openverse. Codex bekijkt de gevonden foto's en kiest er één.",16,LIGHT);
        text(a,"Je deelt het onderwerp. Je scherm, galerij en klembord blijven buiten beeld.",15,MINT);
        return true;
    }
    private void findPhoto(String topic,ArrayList<String> skip){
        long turn=++revision;modelUsed=true;
        LinearLayout a=card("Foto zoeken","Bezig…",null,"Annuleer",()->c.cancel("Gestopt"));
        text(a,topic,21,Color.WHITE);
        text(a,"Ik vergelijk openbare foto's. Met STOP breek je de zoekopdracht af.",16,LIGHT);
        ModelLink.photo(topic,skip,(p,err)->{
            if(turn!=revision||c.mode!=CARD||!c.stopReady()||c.closing)return;
            if(p==null){
                LinearLayout fail=card("Foto zoeken","Wijzig",this::edit,"Sluit",()->c.cancel(null));
                text(fail,err,16,LIGHT);return;
            }
            skip.add(p.id);
            LinearLayout result=card(topic,"Sluit",()->c.cancel(null),"Andere",skip.size()<8?()->findPhoto(topic,skip):null);
            ImageView image=new ImageView(c);image.setImageBitmap(p.image);image.setAdjustViewBounds(true);
            image.setMaxHeight(dp(360));image.setScaleType(ImageView.ScaleType.FIT_CENTER);
            image.setContentDescription(p.answer);result.addView(image,new LinearLayout.LayoutParams(MATCH_PARENT,WRAP_CONTENT));
            text(result,p.answer,17,Color.WHITE);text(result,p.credit,14,LIGHT);
            LinearLayout actions=row(result);
            button(actions,"Bekijk bron",false,()->{
                c.cancel(null);
                try{c.startActivity(new Intent(Intent.ACTION_VIEW,android.net.Uri.parse(p.link)).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK));}
                catch(RuntimeException e){c.hint("De bron kon niet worden geopend.");}
            });
            button(actions,"Nieuwe foto",false,()->{c.draft="Vind een foto van ";edit();});
            resultVisible=true;
        });
    }
    void openTools(TextCommand cmd,boolean pin){
        if(!c.stopReady()||c.closing||c.live.active()||c.task.active())return;
        final boolean instant=submitted&&cmd!=null;
        long turn=++revision;cancelLookup();drop();hush();liveInput=follow=forceQuestion=false;earlier=null;
        if(modelUsed){ModelLink.stop();modelUsed=false;}
        if(pin&&c.window(true,null,true)==null){c.hint("Tik eerst in een tekstvak.");return;}
        card("Tekst bewerken","Even…",null,"Sluit",()->c.cancel(null));
        tasks.postDelayed(()->{
            if(turn!=revision||c.mode!=CARD||!c.stopReady()||c.closing)return;
            try{
                EditorTarget field=EditorTarget.get(c,false);
                if(instant&&field!=null&&c.direct()&&cmd.kind==TextCommand.POINTER){
                    c.keys.start(field,cmd.value);return;
                }
                if(instant&&field!=null&&c.direct()&&field.available(cmd.kind)&&
                   cmd.insertNow(field.start,field.end)){
                    boolean done=field.apply(c,CARD,cmd.kind,cmd.value);
                    c.cancel(done?"Tekst ingevoegd":"Controleer het tekstvak.");return;
                }
                if(instant&&field!=null&&c.direct()&&field.available(cmd.kind)&&
                   (cmd.kind==TextCommand.ALL||cmd.kind==TextCommand.COPY||cmd.kind==TextCommand.ALL_COPY||
                    cmd.kind==TextCommand.START||cmd.kind==TextCommand.END)){
                    boolean done=field.apply(c,CARD,cmd.kind,"");
                    c.cancel(!done?"Controleer het tekstvak.":cmd.kind==TextCommand.COPY||
                        cmd.kind==TextCommand.ALL_COPY?"Gekopieerd":null);return;
                }
                new TextTools(c,field).show(cmd==null?TextCommand.MENU:cmd.kind,cmd==null?"":cmd.value);
            }catch(RuntimeException e){c.cancel("Tik eerst in het tekstvak en houd Vraag AI ingedrukt.");}
        },pin?60:270);
    }
    void liveEdit(String draft){
        liveEdit(draft,null);
    }
    void liveEdit(String draft,Live.Prior context){
        earlier=context;c.draft=draft;liveInput=true;follow=forceQuestion=false;write();
    }
    void liveContinue(String text,Live.Prior context){
        earlier=context;liveInput=true;liveGoal(text);
    }
    private void another(Live.Prior context,boolean voice){
        c.cancel(null);
        if(c.closing||!c.stopReady())return;
        if(voice){
            earlier=context;liveInput=true;listen();
            if(c.mode!=LISTEN&&c.mode!=WRITE){earlier=null;liveInput=false;}
            return;
        }
        if(c.window(true,null,true)!=null)liveEdit("",context);
        else c.hint("Open de app waarin je verder wilt en kies Vraag AI.");
    }
    void liveGoal(String value){
        if(special(value))return;
        String goal=value==null?"":value.trim().replaceAll("\\s+"," ");
        boolean watching=Live.guideOnly(goal);
        goal=goal.replaceFirst("(?iu)^(?:live|help live|kijk mee)(?:[, ]+|$)","").trim();
        if(watching&&goal.isEmpty())goal="Leg kort uit wat er op dit scherm verandert.";
        if(!Assistant.clean(goal,Live.MAX_GOAL)){problem(GoalInput.localReason(goal));return;}
        if(goal.matches("(?iu)^(?:stop|stoppen|annuleer)[.!]?$")){c.cancel("Gestopt");return;}
        c.draft=goal;c.typed=true;forceQuestion=follow=liveInput=false;drop();hush();
        if(modelUsed){ModelLink.stop();modelUsed=false;}
        Live.Prior context=earlier;earlier=null;
        if(submitted&&context==null&&!watching)c.livePanel.request(goal);
        else if(submitted&&context!=null&&!watching)c.livePanel.followHere(goal,context);
        else c.livePanel.preview(goal,watching,context);
    }
    void liveDetails(String goal,String message,Runnable resume,Runnable edit){
        LinearLayout a=card("Live staat op pauze","Verder",resume,"Wijzig",edit);
        text(a,message,19,Color.WHITE).setTextIsSelectable(true);copyButton(a,message);
        text(a,goal,15,MINT);
        text(a,"Ik deel nu niets. Met Verder kijk ik opnieuw.",15,LIGHT);
        if(!c.live.demo())button(a,"Nieuwe aanwijzing",true,()->another(Live.Prior.from(goal,message),false));
        button(a,"Lees voor",false,()->readOut(message));
        button(a,"Stop en sluit",false,()->c.cancel(null));
    }
    void liveQuestion(String question){
        c.draft="";write();
        if(c.mode!=WRITE||c.input==null||c.closing||!c.live.asking())return;
        c.input.setHint("Je keuze…");
        c.input.setFilters(new InputFilter[]{new InputFilter.LengthFilter(120)});
        c.second.setEnabled(false);c.second.setAlpha(.32f);
        c.first.setContentDescription("Antwoord en ga verder");
        makeReplyBox();
        c.reply.show(question,0,17);
    }
    void liveVision(String reason,String names,Runnable approve,Runnable remember){
        LinearLayout area=card("Verder met beeld","Deel + verder",approve,"Sluit",()->c.cancel("Gestopt"));
        text(area,reason,17,Color.WHITE);
        text(area,"Met Deel + verder deel je vanaf nu vensterbeelden van "+names+" met Codex voor deze taak. Ook privé-inhoud kan zichtbaar zijn.",15,0xffffd78c);
        if(remember!=null){
            button(area,"Deel + onthoud",false,remember);
            text(area,"Geldt ook voor nieuwe taken in deze apps tot STOP, scherm uit of ontkoppelen.",14,LIGHT);
        }
    }
    void liveReview(String label,String details,Runnable approve){
        LinearLayout a=card("Jouw keuze","Uitvoeren",approve,"Overslaan",()->c.live.pause("Stap overgeslagen. Wijzig je doel of stop."));
        text(a,label,20,Color.WHITE);
        text(a,details,16,LIGHT);
        text(a,"Ik controleer de knop opnieuw voordat ik tik.",15,LIGHT);
    }
    void liveResult(String goal,String message,boolean ok,int count,int turns,int milliseconds,boolean audio,boolean demo,String basis,boolean inference){
        hush();
        Live.Prior context=demo?null:Live.Prior.from(goal,message);
        LinearLayout a=card(!ok?"Niet afgerond":demo?"Proef gelukt":inference?"Volgens Codex":"Gecontroleerd","Sluit",()->c.cancel(null),demo?"Opnieuw":"Vervolg",
             ()->{if(demo){c.cancel(null);LiveLab.again();}else another(context,false);});
        TextView result=text(a,message,18,Color.WHITE);
        result.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        result.setTextIsSelectable(true);copyButton(a,message);
        if(!basis.isEmpty())text(a,"Android  ·  "+basis,14,Neon.FOG);
        resultVisible=true;
        if(!demo&&c.direct()){
            if(audio)readOut(message);
            return;
        }
        text(a,turns==0?"Op je telefoon   ·   "+Live.duration(milliseconds)+"   ·   geen modelvragen":
                count+(count==1?" actie":" acties")+"   ·   "+turns+(turns==1?" modelvraag":" modelvragen")+"   ·   "+Live.duration(milliseconds),14,MINT);
        if(!demo&&(Live.BLANK.equals(message)||Live.BLANK_WATCH.equals(message))&&LiveImage.available(c))
            button(a,"Bekijk voorstel met beeld",false,()->{
                c.cancel(null);
                if(c.window(true,null,true)!=null)c.livePanel.imagePreview(goal,Live.BLANK_WATCH.equals(message));
                else c.hint("Open de app opnieuw.");
            });
        LinearLayout next=row(a);
        if(!demo)button(next,"Praat verder",false,()->another(context,true));
        button(next,"Lees voor",false,()->readOut(message));
        if(audio)readOut(message);
    }
    void liveRead(String value){readOut(value);}
    void liveQuiet(){hush();}
    private void readOut(String text){
        speaking=text;
        if(readerReady){say();return;}
        if(reader!=null)return;
        reader=new TextToSpeech(c,status->{
            if(reader==null)return;
            if(status==TextToSpeech.SUCCESS){
                try{
                    for(Voice v:reader.getVoices()){
                        if("nl".equals(v.getLocale().getLanguage())&&!v.isNetworkConnectionRequired()
                            &&reader.setVoice(v)==TextToSpeech.SUCCESS){
                            readerReady=true;say();return;
                        }
                    }
                }catch(RuntimeException ignored){}
            }
            reader.shutdown();reader=null;
            if(!speaking.isEmpty())c.hint("Geen Nederlandse offline stem beschikbaar.");
        });
    }
    private void say(){
        if((c.mode==CARD||c.mode==LIVE)&&!speaking.isEmpty()&&c.stopReady())
            reader.speak(speaking,TextToSpeech.QUEUE_FLUSH,null,"AI-antwoord");
    }
    private int[] locate(AccessibilityNodeInfo root,String name){
        if(root==null||ownHome()||!Assistant.canPoint(name))return null;
        try{return c.named(root,name);}catch(RuntimeException e){return null;}
    }
    private void point(AccessibilityNodeInfo node,String name){
        int[] at=locate(node,name);
        if(at==null){
            LinearLayout area=card("Geen unieke knop","Knoppen",()->verify(this::guide),"Wijzig",this::edit);
            text(area,"Ik kan ‘"+name+"’ hier niet eenduidig aanwijzen. Er is niets aangetikt.",16,LIGHT);return;
        }
        c.layout(POINT);
        final Marker marker=new Marker(name);
        marker.place(at);c.body.addView(marker,new FrameLayout.LayoutParams(MATCH_PARENT,MATCH_PARENT));
        final long turn=++revision;
        setHeader("Tik hier",()->{
            int[] now=locate(c.window(false),name);
            if(now==null||Math.hypot(now[0]-marker.x,now[1]-marker.y)>dp(10)){
                c.cancel("De knop is verplaatst. Vraag opnieuw.");return;
            }
            c.typed=true;c.plan.clear();c.plan.add(new Moves.Step(name));c.command="";
            c.draft="Tik op ‘"+name+"’";c.review();
        },"Terug",this::edit);
        tasks.postDelayed(new Runnable(){
            final long end=SystemClock.elapsedRealtime()+20000;
            public void run(){
                if(c.mode!=POINT||turn!=revision)return;
                int[] location=locate(c.window(false),name);
                if(location==null||SystemClock.elapsedRealtime()>end){c.cancel(null);return;}
                marker.place(location);tasks.postDelayed(this,450);
            }
        },450);
    }
    private final class Marker extends View {
        final String label;
        int x,y;
        final Paint paint=new Paint(Paint.ANTI_ALIAS_FLAG);
        final int[] loc=new int[2];
        Marker(String label){
            super(c);this.label=label;setClickable(true);setBackgroundColor(0x3904121d);
            setContentDescription("Hier staat "+label+". Kies Tik hier om de tik te bekijken.");
        }
        void place(int[] at){x=at[0];y=at[1];invalidate();}
        @Override protected void onDraw(Canvas canvas){
            super.onDraw(canvas);
            getLocationOnScreen(loc);
            float cx=x-loc[0],cy=y-loc[1];
            paint.setStyle(Paint.Style.STROKE);paint.setColor(INK);paint.setStrokeWidth(dp(7));
            canvas.drawCircle(cx,cy,dp(25),paint);
            paint.setColor(MINT);paint.setStrokeWidth(dp(4));canvas.drawCircle(cx,cy,dp(25),paint);
            float high=cy>dp(110)?cy-dp(72):cy+dp(72);
            high=Math.max(dp(25),Math.min(getHeight()-dp(25),high));
            paint.setTypeface(Typeface.DEFAULT_BOLD);paint.setTextSize(dp(16));
            String visible=TextUtils.ellipsize("Hier  ·  "+label,new TextPaint(paint),
                Math.max(12,getWidth()-dp(60)),TextUtils.TruncateAt.END).toString();
            float half=paint.measureText(visible)/2+dp(16);
            float left=Math.max(dp(6),Math.min(getWidth()-2*half-dp(6),cx-half));
            paint.setStyle(Paint.Style.FILL);
            canvas.drawRoundRect(left,high-dp(21),left+2*half,high+dp(21),dp(17),dp(17),paint);
            paint.setColor(INK);canvas.drawText(visible,left+dp(16),high+dp(6),paint);
        }
    }
}
