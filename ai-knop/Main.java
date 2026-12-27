package nl.lokaal.aiknop;
import android.app.*;
import android.content.*;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.provider.Settings;
import android.view.*;
import android.widget.*;

public class Main extends Activity {
 static Main active;
 static boolean foreground(){return active!=null&&active.hasWindowFocus()&&!active.isFinishing()&&!active.isDestroyed();}
 private String requestedTask="";
 static final int NAVY=Neon.BLACK, SURFACE=Neon.WELL, MINT=Neon.ICE;
 static final int INK=Neon.BLACK, LIGHT=Neon.FOG;
 LinearLayout box,details;
 TextView trialMode,controlsStatus,proposalText,status,connection,explain;
 Button link,start,stopBubble,disable,configure,settingsButton,assistant,disconnect,testLive,testImage;
 boolean waiting,live;
 Switch images;
 Button updateSource;
 Switch toggle(String text,boolean on){
  Switch sw=new Switch(this);sw.setText(text);sw.setTextSize(17);sw.setTextColor(Color.WHITE);
  sw.setMinHeight(dp(52));sw.setFilterTouchesWhenObscured(true);sw.setChecked(on);box.addView(sw);
  return sw;
 }
 int dp(int n){return Math.round(getResources().getDisplayMetrics().density*n);}
 TextView label(String s,int size,int color){
  TextView t=new TextView(this);t.setText(s);t.setTextSize(size);t.setTextColor(color);
  t.setPadding(dp(2),dp(6),dp(2),dp(6));box.addView(t);
  return t;
 }
 void heading(String name){
  TextView h=label(name,21,Color.WHITE);
  h.setPadding(dp(2),dp(18),0,dp(2));h.setTypeface(Typeface.DEFAULT_BOLD);
  h.setAccessibilityHeading(true);
 }
 void style(Button b,int bg,int color,int height){
  GradientDrawable shape=bg==MINT?Neon.gradient(this,MINT,Neon.BLUE,19):Neon.surface(this,bg,Neon.LINE,17);
  b.setBackground(new android.graphics.drawable.RippleDrawable(
      android.content.res.ColorStateList.valueOf(0x33ffffff),shape,null));
  b.setTextColor(color);b.setMinHeight(dp(height));b.setPadding(dp(12),dp(9),dp(12),dp(9));
 }
 Button button(String text,View.OnClickListener action){
  Button b=new Button(this);b.setText(text);b.setAllCaps(false);b.setTextSize(17);
  style(b,SURFACE,Color.WHITE,50);b.setOnClickListener(action);
  LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(-1,-2);lp.topMargin=dp(8);
  box.addView(b,lp);return b;
 }
 boolean returningLink;
 private boolean screenAvailable(){
  android.os.PowerManager power=getSystemService(android.os.PowerManager.class);
  KeyguardManager keyguard=getSystemService(KeyguardManager.class);
  return power!=null&&power.isInteractive()&&keyguard!=null&&!keyguard.isKeyguardLocked();
 }
 public void onCreate(Bundle b){
  super.onCreate(b);
  returningLink=ModelLink.ACTION.equals(getIntent().getAction())&&
       (getIntent().getBooleanExtra("herkoppel",false)||!screenAvailable());
  startText=!returningLink&&b==null&&(Intent.ACTION_MAIN.equals(getIntent().getAction())&&
       getIntent().hasCategory(Intent.CATEGORY_LAUNCHER)||ModelLink.ACTION.equals(getIntent().getAction())&&
       getIntent().getBooleanExtra("typ",false));
  ScrollView page=new ScrollView(this);page.setBackground(new GradientDrawable(GradientDrawable.Orientation.TL_BR,new int[]{0xff10191f,NAVY,0xff090d10}));
  LinearLayout home=new LinearLayout(this);home.setOrientation(LinearLayout.VERTICAL);
  home.setOnApplyWindowInsetsListener((v,insets)->{
   Insets i=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());
   v.setPadding(i.left+dp(18),i.top+dp(Controls.instance==null?14:64),
        i.right+dp(18),i.bottom+dp(24));return insets;
  });
  box=home;page.addView(home);setContentView(page);
  Neon.Key wave=new Neon.Key(this);
  wave.face(Neon.WAVE,null,0xff111e30,MINT,0xff255d71);
  wave.setImportantForAccessibility(View.IMPORTANT_FOR_ACCESSIBILITY_NO);
  LinearLayout.LayoutParams badge=new LinearLayout.LayoutParams(dp(54),dp(54));
  badge.topMargin=dp(24);badge.bottomMargin=dp(12);box.addView(wave,badge);
  TextView title=label("AI-knop",32,Color.WHITE);
  title.setTypeface(Typeface.DEFAULT_BOLD);title.setAccessibilityHeading(true);
  connection=label("",15,MINT);
  connection.setTypeface(Typeface.DEFAULT_BOLD);
  assistant=button("Vraag Codex",v->{
   if(Controls.instance!=null){
    if(Controls.busy()){Toast.makeText(this,"Sluit eerst de opdracht met STOP",Toast.LENGTH_SHORT).show();return;}
    liveText();
   }else direct();
  });
  assistant.setFilterTouchesWhenObscured(true);
  style(assistant,MINT,INK,61);assistant.setTextSize(21);assistant.setTypeface(Typeface.DEFAULT_BOLD);
  explain=label("",15,LIGHT);

  proposalText=label("",16,0xfffce59f);proposalText.setVisibility(View.GONE);
  link=button("Koppel via Termux",v->{
   if(!Speak.launch(this,"termux"))Toast.makeText(this,"Open Termux en typ ai live",Toast.LENGTH_SHORT).show();
  });
  link.setFilterTouchesWhenObscured(true);
  configure=button("Bediening instellen",v->settings());
  details=new LinearLayout(this);details.setOrientation(LinearLayout.VERTICAL);
  settingsButton=button("Meer instellingen en uitleg",v->{
   boolean open=details.getVisibility()!=View.VISIBLE;showDetails(open);
   if(open)page.post(()->page.smoothScrollTo(0,Math.max(0,settingsButton.getTop()-dp(70))));
  });
  home.addView(details);
  showDetails(b!=null && b.getBoolean("details",false)||Transfer.ACTION.equals(getIntent().getAction())&&Controls.instance!=null&&Proposal.DEMO.equals(Controls.instance.waitingText()));
  box=details;
  button("Zijknop instellen",v->{
   for(String action:new String[]{"com.samsung.android.intent.action.SIDE_KEY_DOUBLE_PRESS_SETTINGS",
         "com.samsung.android.intent.action.SIDE_KEY_SETTINGS",Settings.ACTION_SETTINGS}){
    try{startActivity(new Intent(action).setPackage("com.android.settings"));return;}
    catch(RuntimeException ignored){}
   }
   Toast.makeText(this,"Open Instellingen → Geavanceerde functies → Zijknop",Toast.LENGTH_LONG).show();
  });
  label("Kies bij Twee keer drukken de app AI-spraak. Druk tijdens een opdracht opnieuw dubbel om te stoppen. De vorige snelkoppeling wordt vervangen.",15,LIGHT);
  heading("Interface");
  SharedPreferences visual=getSharedPreferences("controls",MODE_PRIVATE);
  Switch edge=toggle("Jarvis-randlicht en teksteffecten",visual.getBoolean("edgeLights",true));
  edge.setOnCheckedChangeListener((v,on)->{
   visual.edit().putBoolean("edgeLights",on).apply();
   if(Controls.instance!=null)Controls.instance.refreshGlow();
  });
  label("Lichteffecten reageren alleen op je eigen AI-invoer. Spaarstand en uitgeschakelde Android-animaties maken het licht statisch.",15,LIGHT);
  heading("Schermopname");
  label("Typ ‘opname aan’ in de AI-balk om AI-knop vijf minuten zichtbaar te maken in je eigen schermopname. Ook je tekst is dan zichtbaar. STOP schermt AI-knop weer af. Stop de opname zelf in Samsung.",15,LIGHT);
  heading("Direct");
  SharedPreferences controls=getSharedPreferences("controls",MODE_PRIVATE);
  Switch direct=new Switch(this);
  direct.setText("Eén akkoord per opdracht");direct.setTextSize(17);direct.setTextColor(Color.WHITE);
  direct.setMinHeight(dp(52));direct.setChecked(controls.getBoolean("direct",true));
  direct.setFilterTouchesWhenObscured(true);
  direct.setOnCheckedChangeListener((v,enabled)->{
   controls.edit().putBoolean("direct",enabled).apply();
   ModelLink.forgetApps();refresh();
  });
  box.addView(direct);
  label("Gewone stappen en herkenbare resultaten in lijsten gaan direct. Bij een onduidelijke knop of echte keuze pauzeert de app. STOP trekt je akkoord in. Je doel kan direct naar Codex gaan, een openbare beeldzoekvraag naar de zoekdienst.",15,LIGHT);
  Switch all=new Switch(this);
  all.setText("Alle gewone apps");all.setTextSize(17);all.setTextColor(Color.WHITE);
  all.setMinHeight(dp(52));all.setFilterTouchesWhenObscured(true);
  all.setChecked(controls.getBoolean("allApps",true));
  all.setOnCheckedChangeListener((v,enabled)->{
   controls.edit().putBoolean("allApps",enabled).apply();
   ModelLink.forgetApps();refresh();
  });
  box.addView(all);
  label("Codex krijgt de gekozen appnamen, knoppen en stapresultaten. STOP breekt de opdracht af.",15,LIGHT);
  label("AI-knop kan een bekende menuroute 7 dagen op je telefoon onthouden. Geen zoektermen of beelden. Typ ‘routes uit’, ‘routes aan’ of ‘routes wissen’.",15,LIGHT);
  images=toggle("Beeld bij een genoemde app",controls.getBoolean("autoImage",false));
  images.setOnCheckedChangeListener((v,on)->{
   controls.edit().putBoolean("autoImage",on).apply();ModelLink.forgetImages();
  });
  label("Bij een eigen opdracht in één genoemde app mag AI-knop zo nodig het appvenster met Codex delen. Ook privé-inhoud kan zichtbaar zijn. Typ ‘beeld uit’ om dit uit te zetten.",15,LIGHT);
  button("Vergeet goedgekeurde apps",v->{
   all.setChecked(false);images.setChecked(false);ModelLink.forgetApps();MenuStore.clear(this);
   Toast.makeText(this,"Opgeslagen keuzes gewist",Toast.LENGTH_SHORT).show();
  });
  heading("Updates");
  Switch updates=toggle("Automatisch bijwerken",SelfUpdate.enabled(this));
  updates.setOnCheckedChangeListener((v,on)->{
   SelfUpdate.enable(this,on);ModelLink.reportUpdates(this);refresh();
   if(on)SelfUpdate.setup(this);
  });
  updateSource=button("Updates toestaan in Android",v->SelfUpdate.setup(this));
  updateSource.setFilterTouchesWhenObscured(true);
  label("Alleen nieuwe, lokaal geteste versies van AI-knop met dezelfde ondertekening en zonder extra rechten. Android kan nog om akkoord vragen.",15,LIGHT);
  heading("Codex");
  testLive=button("Proef met Codex",v->LiveLab.launch(this,false));
  testLive.setFilterTouchesWhenObscured(true);
  testImage=button("Kleurproef met beeld",v->LiveLab.previewColor(this));
  testImage.setFilterTouchesWhenObscured(true);
  disconnect=button("Koppeling sluiten",v->{Controls.halt();ModelLink.disconnect();refresh();});
  if(b==null && ModelLink.ACTION.equals(getIntent().getAction()))ModelLink.connect(this,getIntent());
  heading("Tikken en swipen");
  trialMode=label("",16,LIGHT);
  Button test=button("Start proef",v->{
   if(!hasWindowFocus())return;
   if(live!=(Controls.instance!=null)){refresh();return;}
   Practice.launch(this,live);
  });
  style(test,SURFACE,Color.WHITE,54);test.setTextSize(19);test.setTypeface(Typeface.DEFAULT_BOLD);
  test.setFilterTouchesWhenObscured(true);
  label("Je kunt de proef altijd stoppen met de rode STOP onderaan.",15,LIGHT);
  if(b==null && Transfer.ACTION.equals(getIntent().getAction())){
   String note;
   try{
    String offer=Transfer.read(this,getIntent());
    if(Proposal.DEMO.equals(offer))note="Tik op Start proef.";
    else if(Controls.instance==null)note="Bediening staat uit. Je kunt wel de lokale demo starten.";
    else if(!Controls.instance.offer(offer))note="Rond de huidige reeks af of tik op STOP en probeer het opnieuw.";
    else if(Goal.draft(offer)){
     Goal g=Goal.local(offer.substring(5));
     if((g==null||!g.app.isEmpty())&&TextCommand.parse(offer.substring(5))==null)requestedTask=offer;
     note=requestedTask.isEmpty()?"Open de doelapp en tik op Voorstel.":"Controleer je taak uit Termux.";
    }else note="Voorstel uit Termux ontvangen.";
   }catch(Exception e){note="Dit voorstel is verlopen of niet leesbaar. Vraag het opnieuw aan.";}
   Toast.makeText(this,note,Toast.LENGTH_LONG).show();
  }
  button("Zelf oefenen",v->startActivity(new Intent(this,Practice.class)));
  heading("Scherm en spraak");
  button("Screenshot of video kiezen",v->startActivity(new Intent(this,Pick.class)));
  button("Praat",v->{
   if(Controls.instance!=null&&!Controls.busy())Controls.instance.helper.listen();
   else if(Controls.instance==null)VoiceMain.launch(this);
   else Toast.makeText(this,"Sluit eerst de opdracht met STOP",Toast.LENGTH_SHORT).show();
  });
  label("Je kiest zelf wat je deelt via Termux. De spraakdienst kan audio online verwerken.",15,LIGHT);
  heading("Zwevende AI-knop");
  status=label("",16,MINT);
  start=button("Knop aanzetten",v->{
   if(Settings.canDrawOverlays(this))activate();
   else{waiting=true;startActivity(new Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION,Uri.parse("package:"+getPackageName())));}
  });
  stopBubble=button("Knop uitzetten",v->{
   Controls.halt();stopService(new Intent(this,Bubble.class));
   Toast.makeText(this,"Knop uit",Toast.LENGTH_SHORT).show();
  });
  heading("Tikken en swipen");
  controlsStatus=label("",16,MINT);
  disable=button("Bediening uitschakelen",v->{
   Controls service=Controls.instance;
   if(service!=null){Controls.halt();service.disableSelf();}
   else refresh();
  });
  heading("Actie bij tikken");
  SharedPreferences prefs=getSharedPreferences("pos",0);
  RadioGroup options=new RadioGroup(this);
  String[] names={"ChatGPT openen","Nederlandse spraakopdrachten","Schermhulp via Termux"};
  for(int n=0;n<names.length;n++){
   RadioButton option=new RadioButton(this);
   option.setId(n+1);option.setText(names[n]);option.setTextColor(Color.WHITE);
   option.setTextSize(16);option.setMinHeight(dp(48));options.addView(option);
  }
  options.check(prefs.getBoolean("pick",false)?3:(prefs.getBoolean("voice",false)?2:1));
  options.setOnCheckedChangeListener((g,id)->prefs.edit().putBoolean("voice",id==2).putBoolean("pick",id==3).apply());
  box.addView(options);
  label("Sleep de zwevende knop naar een handige plek. Houd hem ingedrukt om hem te sluiten.",16,LIGHT);
  if(android.os.Build.VERSION.SDK_INT>=33)button("Toevoegen aan snelpaneel",v->{
   getSystemService(StatusBarManager.class).requestAddTileService(new ComponentName(this,Quick.class),"AI-knop",
    android.graphics.drawable.Icon.createWithResource(this,getResources().getIdentifier("tile","drawable",getPackageName())),
    getMainExecutor(),r->Toast.makeText(this,r==1||r==2?"Tegel beschikbaar":"Voeg AI-knop handmatig toe in het snelpaneel",1).show());
  });
  heading("Opdrachten typen");
  label("Tik in een tekstvak en houd Vraag AI ingedrukt. Via ••• kun je ook tekenen of een foto of video kiezen.",16,LIGHT);
  label("Tik op de microfoon of Vraag AI. Stel je vraag, of zeg ‘waar zit Zoeken?’ om de knop aan te wijzen. Probeer ‘tik op Zoeken’ of ‘swipe omhoog 3x’. Controleer de stappen en tik op Start.",16,LIGHT);
  label("Typ ‘snelheid’ voor de wachttijden, ‘taaklog’ voor het verloop of ‘taaklog uit’ om te wissen en uit te zetten. Termux bewaart lokaal de stappen en tijden van maximaal 12 gekoppelde taken. Na 24 uur worden ze bij gebruik opgeruimd. Het taaklog bevat geen tekst, appnamen of beelden.",15,LIGHT);
  label("Typ ‘testlog aan’ voor extra metingen per opdracht. ‘testlog’ toont het verslag. Met ‘testlog uit’ stop je deze metingen. ‘testlog wis’ wist ook de extra gegevens.",15,LIGHT);
  label("STOP wist de volgende stappen. Een begonnen beweging kan nog aflopen. Bij scherm uit stopt de reeks ook. Vermijd betalingen, wachtwoorden en bevestigingen.",16,LIGHT);
  heading("Schermhulp en spraak");
  label("Voeg in Vraag AI een afbeelding of maximaal drie beelden uit een video toe. Voor de aparte route naar Termux kies je een screenshot of video en tik je op EDIT. Bevestig wat naar Codex mag. De kopie blijft in Termux staan.",16,LIGHT);
  label("Probeer ‘zoek op YouTube naar origami’, ‘vind de knop Help’ of ‘ga in YouTube naar Bibliotheek’. Met Praat pauzeer je om de opdracht te veranderen.",16,LIGHT);
  label("Kies in de balk ••• → Meekijken. Meekijken vraagt apart om beeld. Met Deel + start deel je tijdelijk beelden van het gekozen venster via Termux met Codex. STOP beëindigt de sessie.",16,LIGHT);
  button("Digitale assistent kiezen (optioneel)",v->startActivity(new Intent(Settings.ACTION_VOICE_INPUT_SETTINGS)));
  label("AI-knop 10.8",14,LIGHT);
  box=home;
  if(b==null&&DeviceCheck.ACTION.equals(getIntent().getAction()))DeviceCheck.start(this,getIntent());
  if(b==null&&ReportExport.ACTION.equals(getIntent().getAction()))ReportExport.save(this,getIntent());
 }
 TextSheet sheet;
 private boolean startText;
 void configureUpdates(){
  if(SelfUpdate.setup(this)){startText=true;return;}
  if(Controls.instance!=null)liveText();else direct();
 }
 void direct(){
  if(sheet!=null&&sheet.isShowing())return;
  sheet=new TextSheet(this);sheet.show();
 }
 @Override public void onWindowFocusChanged(boolean focused){
  super.onWindowFocusChanged(focused);
  if(returningLink||!screenAvailable())return;
  if(focused&&SelfUpdate.resume(this))return;
  if(!focused||!startText||isFinishing()||isDestroyed())return;
  startText=false;
  box.post(()->{
   if(!screenAvailable()||!foreground()||active!=this||Controls.busy()||details.getVisibility()==View.VISIBLE)return;
   Controls c=Controls.instance;
   if(c!=null&&c.stopReady()&&c.window(true,null,true)!=null)c.open(true);
   else direct();
  });
 }
 @Override protected void onActivityResult(int request,int result,Intent data){
  super.onActivityResult(request,result,data);
  if(request==InputTrial.REQUEST)DeviceCheck.editorResult(this,result,data);
 }
 @Override public void onDestroy(){
  DeviceCheck.ownerGone(this);
  if(sheet!=null&&sheet.isShowing())sheet.dismiss();
  super.onDestroy();
 }
 void liveText(){
  Controls c=Controls.instance;
  if(c==null){Toast.makeText(this,"Zet Bediening aan voor Live.",Toast.LENGTH_SHORT).show();return;}
  if(Controls.busy()){Toast.makeText(this,"Sluit je huidige opdracht eerst met STOP.",Toast.LENGTH_SHORT).show();return;}
  if(c.window(true,null,true)==null){Toast.makeText(this,"Open een gewone app en tik op Vraag AI.",Toast.LENGTH_SHORT).show();return;}
  c.clearPending();c.open(true);
 }
 void showDetails(boolean open){
  details.setVisibility(open?View.VISIBLE:View.GONE);
  settingsButton.setText(open?"Instellingen sluiten":"Instellingen");
 }
 @Override protected void onSaveInstanceState(Bundle state){
  state.putBoolean("details",details.getVisibility()==View.VISIBLE);super.onSaveInstanceState(state);
 }
 void settings(){
  new AlertDialog.Builder(this).setTitle("Bediening instellen")
   .setMessage("AI-knop • Bediening leest scherminhoud om op je verzoek te tikken, scrollen, zoeken en tekst te bewerken. Je doel kan direct naar Codex via Termux. Live deelt ook gekozen appnamen, knoppen en stapresultaten. Bij Alle gewone apps kan een taak direct beginnen. Met Beeld bij een genoemde app kan Codex tijdens een opdracht het appvenster zien. Ook privé-inhoud kan zichtbaar zijn. Anders kies je zelf Deel + start of Deel + verder. Deel + onthoud geldt voor deze apps tot STOP, scherm uit of ontkoppelen. De spraakdienst kan audio online verwerken. STOP beëindigt de taak. Deze dienst kun je hier ook weer uitzetten.")
   .setNegativeButton("Terug",null).setPositiveButton("Naar toegankelijkheid",(d,i)->startActivity(new Intent(Settings.ACTION_ACCESSIBILITY_SETTINGS))).show();
 }
 void activate(){
  try{startForegroundService(new Intent(this,Bubble.class).putExtra("reset",Bubble.active));}
  catch(RuntimeException e){Bubble.failed(e);}
 }
 void refresh(){
  String offer=Controls.instance==null?"":Controls.instance.waitingText();
  proposalText.setVisibility(offer.isEmpty()?View.GONE:View.VISIBLE);
  if(!offer.isEmpty()&&offer.startsWith("taak ")&&TextCommand.parse(offer.substring(5))!=null)
   proposalText.setText("Tekst bewerken\nTik in het tekstvak van je app en kies Voorstel. Controleer de bewerking. STOP wist het voorstel.");
  else if(!offer.isEmpty())proposalText.setText("Voorstel uit Termux\n"+offer+"\n\nTik op Voorstel. Voor bediening in de huidige app open je die eerst. STOP wist het voorstel.");
  else proposalText.setText("");
  live=Controls.instance!=null;
  boolean linked=ModelLink.ready();
  connection.setText(ModelLink.status()+"   ·   10.8");
  updateSource.setVisibility(SelfUpdate.enabled(this)&&!SelfUpdate.permitted(this)?View.VISIBLE:View.GONE);
  images.setChecked(getSharedPreferences("controls",MODE_PRIVATE).getBoolean("autoImage",false));
  assistant.setText("Typ je opdracht…");link.setVisibility(linked?View.GONE:View.VISIBLE);
  testLive.setVisibility(live&&ModelLink.live()?View.VISIBLE:View.GONE);
  testImage.setVisibility(live&&ModelLink.live()&&LiveImage.available(Controls.instance)?View.VISIBLE:View.GONE);
  disconnect.setVisibility(linked?View.VISIBLE:View.GONE);
  explain.setText(live&&ModelLink.live()?
    (Controls.instance.direct()?"Typ je doel en druk op Ga. STOP breekt af en klapt de balk in.":
    "Tik op Vraag AI of de microfoon. Met STOP breek je de taak af."):
    (linked?"Typ een vraag of open een app. Met STOP sluit je het gesprek.":"Open een app of koppel Codex in Termux via AI → l."));
  trialMode.setText((live?"Met bediening":"Lokale demo")+"  ·  1 tik en 3 swipes omhoog in het oefenscherm.");
  controlsStatus.setText(live?"Bediening aan • Houd Vraag AI ingedrukt om tekst te bewerken.":"Bediening uit • Voor de demo hoef je niets aan te zetten.");
  configure.setVisibility(live?View.GONE:View.VISIBLE);disable.setVisibility(live?View.VISIBLE:View.GONE);
  boolean ok=Settings.canDrawOverlays(this);
  start.setText(!ok?"Toestemming geven":Bubble.active?"Knop terug in beeld":"Knop aanzetten");
  stopBubble.setVisibility(Bubble.active?View.VISIBLE:View.GONE);
  status.setText(Placement.message(ok,Bubble.active,Bubble.failure));
  box.requestApplyInsets();
 }
 public void onPause(){if(active==this)active=null;Bubble.listener=null;super.onPause();}
 @Override public void onStop(){
  if(sheet!=null)sheet.stopWork();
  super.onStop();
 }
 private void showPending(String pending,int count){
  Controls service=Controls.instance;
  if(active!=this||service==null||service.mode!=Controls.IDLE||isFinishing()||isDestroyed()||
      !pending.equals(service.waitingText()))return;
  if(hasWindowFocus()&&service.window(true,null,true)!=null&&getPackageName().equals(service.targetPackage)){
   service.open(true);return;
  }
  if(count<12)box.postDelayed(()->showPending(pending,count+1),65);
 }
 public void onResume(){
  super.onResume();active=this;Bubble.listener=this::refresh;refresh();
  ModelLink.reportUpdates(this);
  if(!requestedTask.isEmpty()){
   String pending=requestedTask;requestedTask="";
   box.postDelayed(()->showPending(pending,0),45);
  }
  if(waiting && Settings.canDrawOverlays(this))activate();
  waiting=false;
 }
}
