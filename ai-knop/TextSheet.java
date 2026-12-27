package nl.lokaal.aiknop;

import android.app.Dialog;
import android.graphics.Color;
import android.graphics.drawable.ColorDrawable;
import android.text.InputFilter;
import android.text.Editable;
import android.text.TextWatcher;
import android.view.*;
import android.view.inputmethod.*;
import android.widget.*;
import java.util.UUID;
import java.util.concurrent.Future;
import static android.view.ViewGroup.LayoutParams.*;
import static android.view.WindowManager.LayoutParams.*;

/** Foreground fallback and voice composer. It may open a new note directly.
 * Other proposals are passed to Controls only while STOP is visible. */
final class TextSheet extends Dialog {
    private final Main home;
    private final ReplyBox bubble;
    private final EditText field;
    private final Button enable;
    private final Neon.Key go;
    private final EdgeBar bar;
    private final String thread=UUID.randomUUID().toString().replace("-","");
    private boolean waiting,owned;
    private final NoteComposer notes=new NoteComposer();
    private Future<?> finder;
    private int d(int n){return Neon.dp(home,n);}
    TextSheet(Main main){
        super(main,android.R.style.Theme_Material_Dialog_NoActionBar);home=main;
        Window win=getWindow();
        win.addFlags(FLAG_HARDWARE_ACCELERATED|Recording.secure());win.setBackgroundDrawable(new ColorDrawable(Color.TRANSPARENT));
        win.setGravity(Gravity.BOTTOM);
        win.setSoftInputMode(SOFT_INPUT_ADJUST_RESIZE|SOFT_INPUT_STATE_ALWAYS_VISIBLE);
        LinearLayout outer=new LinearLayout(home);outer.setOrientation(LinearLayout.VERTICAL);
        bubble=new ReplyBox(home,this::resize);bubble.setVisibility(View.GONE);
        enable=new Button(home);enable.setText("Bediening instellen");enable.setAllCaps(false);
        enable.setFilterTouchesWhenObscured(true);enable.setVisibility(View.GONE);
        enable.setOnClickListener(v->home.settings());
        outer.addView(bubble,new LinearLayout.LayoutParams(MATCH_PARENT,0));
        outer.addView(enable,new LinearLayout.LayoutParams(MATCH_PARENT,d(50)));
        bar=new EdgeBar(home);bar.setGravity(Gravity.CENTER_VERTICAL);bar.seam(true);
        bar.setBackground(Neon.strip(home));bar.setPadding(d(6),d(5),d(6),d(5));
        outer.addView(bar,new LinearLayout.LayoutParams(MATCH_PARENT,d(56)));
        field=new GlowInput(home,bar::edit);field.setHint("Typ je opdracht…");field.setTextSize(16);
        field.setTextColor(Color.WHITE);field.setHintTextColor(Neon.FOG);
        field.setSingleLine(true);field.setPadding(d(12),0,d(8),0);
        field.setBackground(Neon.surface(home,0xff10191f,0xff25383e,15));
        TextActions.prepare(field);bubble.editWith(field);
        field.addTextChangedListener(new TextWatcher(){
            public void beforeTextChanged(CharSequence s,int start,int count,int after){}
            public void onTextChanged(CharSequence s,int start,int before,int count){}
            public void afterTextChanged(Editable s){
                if(isShowing()&&!waiting&&s.length()>0)ModelLink.textHint(TextSheet.this,true);
            }
        });
        field.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO);
        field.setImportantForContentCapture(View.IMPORTANT_FOR_CONTENT_CAPTURE_NO);
        field.setImeOptions(EditorInfo.IME_ACTION_GO|EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING|
           EditorInfo.IME_FLAG_NO_EXTRACT_UI|EditorInfo.IME_FLAG_NO_FULLSCREEN);
        field.setOnEditorActionListener((v,id,e)->{
            if(id!=EditorInfo.IME_ACTION_GO&&id!=EditorInfo.IME_ACTION_DONE&&id!=EditorInfo.IME_ACTION_SEND&&
                (e==null||e.getKeyCode()!=KeyEvent.KEYCODE_ENTER))return false;
            if(e==null||e.getAction()==KeyEvent.ACTION_DOWN&&e.getRepeatCount()==0)send();
            return true;
        });
        bar.addView(field,new LinearLayout.LayoutParams(0,MATCH_PARENT,1));
        go=new Neon.Key(home);go.face(Neon.GO,"Verstuur",Neon.ICE,Neon.BLACK,0);
        go.setFilterTouchesWhenObscured(true);go.setOnClickListener(v->send());
        LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(d(46),MATCH_PARENT);
        lp.setMargins(d(3),0,d(3),0);bar.addView(go,lp);
        Neon.Key stop=new Neon.Key(home);
        stop.face(Neon.LABEL,"Stop en sluit",0xff28171c,0xffffa6ac,0xff6e303c);stop.setText("■ STOP");
        stop.setGravity(Gravity.CENTER);stop.setTypeface(android.graphics.Typeface.DEFAULT_BOLD);
        stop.setSingleLine();stop.setAutoSizeTextTypeUniformWithConfiguration(11,15,1,2);
        stop.setOnClickListener(v->{Recording.off();dismiss();});
        stop.setOnTouchListener((v,e)->{
            if(e.getActionMasked()==MotionEvent.ACTION_DOWN){
                v.performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY);v.performClick();
            }
            return true;
        });
        bar.addView(stop,new LinearLayout.LayoutParams(d(70),MATCH_PARENT));
        outer.addOnLayoutChangeListener((v,l,t,r,b,ol,ot,or,ob)->{if(r-l!=or-ol)resize();});
        outer.setOnApplyWindowInsetsListener((v,i)->{v.post(this::resize);return i;});
        setContentView(outer);
        win.setLayout(MATCH_PARENT,WRAP_CONTENT);
        setOnShowListener(dialog->{
            bar.active(true);
            Recording.attach(this);
            ModelLink.textHint(this,true);
            field.requestFocus();
            field.post(()->{if(isShowing())home.getSystemService(InputMethodManager.class)
              .showSoftInput(field,InputMethodManager.SHOW_IMPLICIT);});
        });
        setOnDismissListener(dialog->{
            bar.active(false);
            ModelLink.textHint(this,false);
            Recording.detach(this);
            if(Controls.instance==null)Recording.off();
            if(finder!=null)finder.cancel(true);
            notes.clear();
            if(owned)ModelLink.stop();
            if(home.sheet==this)home.sheet=null;
        });
    }
    void recordingChanged(){
        Window w=getWindow();
        if(w==null||!isShowing())return;
        w.setFlags(Recording.secure(),FLAG_SECURE);
        field.setHint(Recording.visible()?"● Film · typ je opdracht…":"Je opdracht…");
    }
    private void resize(){
        if(bubble.getVisibility()!=View.VISIBLE)return;
        WindowMetrics m=home.getWindowManager().getCurrentWindowMetrics();
        android.graphics.Insets in=m.getWindowInsets().getInsets(WindowInsets.Type.systemBars()|
            WindowInsets.Type.displayCutout()|WindowInsets.Type.ime());
        int max=Math.min(d(420),m.getBounds().height()-in.top-in.bottom-d(enable.getVisibility()==View.VISIBLE?126:76));
        int width=bubble.getWidth()>0?bubble.getWidth():m.getBounds().width()-in.left-in.right;
        int height=bubble.height(width,max);
        if(bubble.getLayoutParams().height!=height){bubble.getLayoutParams().height=height;bubble.requestLayout();}
    }
    private void waitForReply(boolean busy){
        waiting=busy;go.setAlpha(busy?.55f:1f);
        if(busy){field.setText("");field.setHint(Recording.visible()?"● Film · typ verder…":"Typ verder…");}
    }
    private void error(String text,String prompt){
        waitForReply(false);bubble.show(text,0,16);
        if(field.length()==0){field.setText(prompt);field.setSelection(prompt.length());}
    }
    boolean stopForKey(){
        if(!isShowing())return false;
        if(!waiting&&field.length()>0){
            field.setError("Je tekst blijft staan. Druk op Ga om te versturen.");return true;
        }
        if(waiting||bubble.getVisibility()==View.VISIBLE){Recording.off();dismiss();return true;}
        return false;
    }
    void stopWork(){
        if(isShowing()&&waiting){
            notes.clear();
            if(owned){owned=false;ModelLink.stop();}
            dismiss();
        }
    }
    void speech(String words){field.setText(words);field.setSelection(field.length());send(false);}
    private void picture(String prompt,String topic,java.util.ArrayList<String> skip){
        if(!isShowing()||waiting)return;
        waitForReply(true);owned=true;
        bubble.show(PhotoRequest.art(topic)?"Ik zoek in de museumcollectie…":"Afbeelding zoeken…",0,16);
        ModelLink.photo(topic,skip,thread,(card,problem)->{
            if(!isShowing())return;
            if(card==null){error(problem,prompt);return;}
            waitForReply(false);skip.add(card.id);
            bubble.picture(card,skip.size()>=8?null:()->{
                if(field.length()>0&&!PhotoRequest.another(field.getText().toString().trim())){
                    field.setError("Druk op Ga om je tekst te versturen.");return;
                }
                picture(prompt,topic,skip);
            });
        });
    }
    // Pin the application AFTER dismissing this dialog. Its window id is
    // different from the one Live must verify before the first action.
    private void handoff(Controls c,String text,LinkFrame.Result plan){
        long ticket=c.gate.epoch();
        dismiss();
        home.getWindow().getDecorView().post(new Runnable(){
            int tries;
            public void run(){
                if(c!=Controls.instance||c.closing||!c.direct()||!c.gate.current(ticket)
                    ||Controls.busy()||home.isFinishing()||home.isDestroyed()||Main.active!=home)return;
                if(!home.hasWindowFocus()||!c.stopReady()||c.window(true,null,true)==null||
                   !home.getPackageName().equals(c.targetPackage)){
                    if(++tries<14){home.getWindow().getDecorView().postDelayed(this,55);return;}
                    if(home.hasWindowFocus()){
                        home.direct();home.sheet.error("Het venster wisselde. Druk opnieuw op Ga.",text);
                    }
                    return;
                }
                if(plan!=null)c.livePanel.offer(text,plan);
                else{
                    c.open(true);
                    if(c.mode==Controls.WRITE)c.helper.submit(text);
                }
            }
        });
    }
    private void send(){send(true);}
    private void send(boolean typed){
        if(!isShowing())return;
        if(typed&&Recording.command(home,field))return;
        String s=field.getText().toString().trim().replaceAll("\\s+"," ");
        if(s.matches("(?iu)^(?:stop|stoppen|annuleer|laat maar)[.!]?$")){Recording.off();dismiss();return;}
        if(waiting){field.setError("Wacht even op het antwoord.");return;}
        if(!Assistant.clean(s,Live.MAX_GOAL)){bubble.show(s.isEmpty()?"Typ je opdracht.":GoalInput.localReason(s),0,16);return;}
        if(Controls.busy()){bubble.show("Er loopt al een opdracht.",0,16);return;}
        bar.send();
        enable.setVisibility(View.GONE);
        boolean immediate=home.getSharedPreferences("controls",0).getBoolean("direct",true);
        if(immediate&&notes.handles(s)){
            waitForReply(true);owned=true;
            notes.send(home,s,bubble,field,new NoteComposer.Host(){
                public boolean present(){return isShowing()&&!home.isFinishing()&&!home.isDestroyed();}
                public boolean foreground(){return present()&&getWindow().getDecorView().hasWindowFocus()&&
                    home.getSharedPreferences("controls",0).getBoolean("direct",true);}
                public void done(boolean opened){
                    if(!present())return;
                    waitForReply(false);
                    if(opened)dismiss();
                }
            });return;
        }
        notes.clear();
        if(bubble.next(s))return;
        Controls controls=Controls.instance;
        boolean control=immediate&&controls!=null&&controls.stopReady();
        if(control&&(!owned||s.length()>400)){
            handoff(controls,s,null);
            return;
        }
        String local=GoalInput.localReason(s);
        if(!local.isEmpty()){bubble.show(local,0,16);return;}
        String topic=PhotoRequest.topic(s);
        if(topic!=null&&ModelLink.photos()){
            if(home.getSharedPreferences("controls",0).getBoolean("direct",true)){
                picture(s,topic,new java.util.ArrayList<>());
            }else{
                new android.app.AlertDialog.Builder(home).setTitle("Openbaar zoeken?")
                    .setMessage(topic).setNegativeButton("Terug",null)
                    .setPositiveButton("Zoek",(d,i)->picture(s,topic,new java.util.ArrayList<>())).show();
            }
            return;
        }
        String name=Phone.requested(s);
        if(!name.isEmpty()){
            waitForReply(true);bubble.show("App zoeken…",0,16);
            finder=PhoneApps.find(home,name,matches->{
                if(!isShowing()||!home.hasWindowFocus()&&!getWindow().getDecorView().hasWindowFocus()){
                    if(isShowing())error("Tik op de pijl om opnieuw te proberen.",s);return;
                }
                boolean direct=home.getSharedPreferences("controls",0).getBoolean("direct",true);
                if(direct&&matches.one()){
                    Phone.Entry entry=matches.all.get(0);
                    if(DirectAccess.ordinary(entry)&&LiveFast.parse(s,entry)!=null&&PhoneApps.start(home,entry)){
                        dismiss();return;
                    }
                }
                if(matches.all.isEmpty()){error("Geen app gevonden met die naam.",s);return;}
                dismiss();PhoneApps.offer(home,name,false);
            });return;
        }
        if(!ModelLink.ready()){error("Koppel Codex in Termux met AI → l. Je tekst blijft staan.",s);return;}
        waitForReply(true);owned=true;bubble.show("Even denken…",0,16);
        boolean route=immediate&&ModelLink.live()&&GoalInput.allowed(s);
        ModelLink.chat(s,thread,route,(answer,problem)->{
            if(!isShowing())return;
            if(answer==null){error(problem,s);return;}
            if(route&&!answer.apps.isEmpty()&&field.length()==0){
                Controls active=Controls.instance;
                if(active==null){
                    enable.setVisibility(View.VISIBLE);
                    error("Bediening staat uit. Zet die aan en druk opnieuw op Ga. Je opdracht blijft staan.",s);return;
                }
                if(Controls.busy()||!active.stopReady()||!active.direct()){
                    error("Bediening is nog niet klaar. Probeer opnieuw zodra STOP zichtbaar is.",s);return;
                }
                handoff(active,s,answer);return;
            }
            waitForReply(false);bubble.show(answer.text,answer.rows,answer.font);
        });
    }
}
