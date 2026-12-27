package nl.lokaal.aiknop;

import android.accessibilityservice.*;
import android.app.KeyguardManager;
import android.content.*;
import android.content.res.Configuration;
import android.graphics.*;
import android.graphics.drawable.GradientDrawable;
import android.os.*;
import android.text.*;
import android.view.*;
import android.view.accessibility.*;
import android.view.inputmethod.*;
import android.widget.*;
import java.util.ArrayList;
import java.util.List;

import static android.view.ViewGroup.LayoutParams.*;
import static android.view.WindowManager.LayoutParams.*;

public class Controls extends AccessibilityService {
 static Controls instance;
 private final Proposal pending=new Proposal();
 private final Handler expiry=new Handler(Looper.getMainLooper());
 String waitingText(){return pending.peek(SystemClock.elapsedRealtime());}
 void idlePrompt(){
  if(first!=null&&mode==IDLE)first.setText(!waitingText().isEmpty()?"Voorstel":
      "AI");
 }
 void clearPending(){
  pending.clear();expiry.removeCallbacksAndMessages(null);
  idlePrompt();
  Bubble.signal();
 }
 boolean offer(String text){
  if(mode==CARD&&helper.resultVisible&&!live.active())cancel(null);
  if(mode!=IDLE || !stopReady())return false;
  clearPending();
  pending.offer(text,SystemClock.elapsedRealtime());
  expiry.postDelayed(this::clearPending,Proposal.TTL);
  first.setText("Voorstel");
  Bubble.signal();return true;
 }
 static final int IDLE=0, WRITE=1, DRAW=2, REVIEW=3, PLAY=4;
 static final int LISTEN=5, VERIFY=6, CARD=7, POINT=8;
 static final int TASK=9, PAUSED=10;
 static final int LIVE=11,LIVE_PAUSE=12,PICK_APPS=13;
 final Companion helper=new Companion(this);
 final TaskRunner task=new TaskRunner(this);
 final LiveAgent live=new LiveAgent(this);
 final LivePanel livePanel=new LivePanel(this);
 boolean liveBottom;
 static final int DARK=Neon.BLACK, MUTED=Neon.WELL, MINT=Neon.ICE;
 final KeyboardDock dock=new KeyboardDock(this);
 final ScreenEdge edge=new ScreenEdge(this);
 final StopGate gate=new StopGate();
 TaskCursor pointer;
 final KeyPointer keys=new KeyPointer(this);
 private boolean rapid;
 final SidePress side=new SidePress();
 private final MenuStore menus=new MenuStore(this);
 MenuMemory.Store menus(){return menus;}
 boolean direct(){
  return getSharedPreferences("controls",MODE_PRIVATE).getBoolean("direct",true);
 }
 boolean allApps(){
  return direct()&&getSharedPreferences("controls",MODE_PRIVATE).getBoolean("allApps",true);
 }
 boolean autoImage(){
  return allApps()&&getSharedPreferences("controls",MODE_PRIVATE).getBoolean("autoImage",false);
 }
 void preparing(String label){
  layout(VERIFY);first.setText(label);second.setText("Annuleer");
 }
 void armDirect(String label,Runnable execute){
  if(closing||!stopReady()||!direct())return;
  final long ticket=gate.epoch();
  preparing(label);
  actions.postDelayed(()->{
   if(!gate.current(ticket)||closing||mode!=VERIFY)return;
   if(!stopReady()||!direct()||!startWindow()){cancel("Scherm gewijzigd. Gestopt.");return;}
   execute.run();
  },allApps()&&!label.startsWith("Beeld · ")?160:320);
 }
 boolean tucked;
 private final Handler feedback=new Handler(Looper.getMainLooper());
 private void resetStop(){
  feedback.removeCallbacksAndMessages(null);
  if(stop!=null)stop.setText("■ STOP");
 }
 void stopNow(){
  DeviceCheck.stop();ReportExport.stop();
  if(closing)return;
  Main owner=Main.active;
  if(owner!=null&&owner.sheet!=null)owner.sheet.stopWork();
  ModelLink.forgetImages();
  gate.pressed(SystemClock.uptimeMillis());
  stop.performHapticFeedback(HapticFeedbackConstants.VIRTUAL_KEY);
  // Invalidate queued work even if this tap landed while a panel was closing.
  run.stop();actions.removeCallbacksAndMessages(null);
  cancel(null);
  if(closing)return;
  ModelLink.abortPending();
  Recording.off();
  tucked=true;layout(IDLE);
  stop.setText("Gestopt");
  ((Neon.Key)stop).face(Neon.LABEL,"Gestopt",MINT,DARK,0);
  stop.announceForAccessibility("Gestopt");
  feedback.postDelayed(()->{
   if(!closing&&mode==IDLE&&tucked){resetStop();styleHeader(IDLE);}
  },1100);
 }
 final Handler actions=new Handler(Looper.getMainLooper());
 final Moves.Run run=new Moves.Run();
 final ArrayList<Moves.Step> plan=new ArrayList<>();
 private Practice trialWindow;
 int mode=IDLE, targetId=-1;
 boolean typed, registered, closing;
 long deadline;
 String targetPackage="", draft="", command="";
 Phone.Entry nextApp;
 long canStart;
 final Rect field=new Rect(), targetBounds=new Rect();
 WindowManager wm;
 WindowManager.LayoutParams params;
 LinearLayout root;
 EdgeBar header;
 FrameLayout body;
 TextView first,second,stop,mic,ribbon;
 int barWidth;
 EditText input;
 ReplyBox reply;
 Pad pad;
 static boolean busy(){return instance!=null && (instance.mode!=IDLE||!instance.waitingText().isEmpty());}
 static boolean halt(){
  if(!busy())return false;
  instance.stopNow();
  return true;
 }
 int dp(int n){return Math.round(getResources().getDisplayMetrics().density*n);}
 void hint(String s){Toast.makeText(this,s,Toast.LENGTH_SHORT).show();}
 boolean unlocked(){
  return getSystemService(PowerManager.class).isInteractive() &&
   !getSystemService(KeyguardManager.class).isKeyguardLocked();
 }
 final BroadcastReceiver screen=new BroadcastReceiver(){
  public void onReceive(Context c,Intent i){
   if(root==null)return;
   if(Intent.ACTION_SCREEN_OFF.equals(i.getAction()) || !unlocked()){
    Recording.off();
    ModelLink.forgetImages();
    cancel(null);edge.clear();root.setVisibility(View.GONE);
   }else{root.setVisibility(View.VISIBLE);dock.changed();}
  }
 };
 @Override protected void onServiceConnected(){
  if(instance==this)return;
  instance=this;closing=false;
  wm=getSystemService(WindowManager.class);
  IntentFilter filter=new IntentFilter(Intent.ACTION_SCREEN_OFF);
  filter.addAction(Intent.ACTION_SCREEN_ON);filter.addAction(Intent.ACTION_USER_PRESENT);
  if(Build.VERSION.SDK_INT>=33)registerReceiver(screen,filter,Context.RECEIVER_NOT_EXPORTED);
  else registerReceiver(screen,filter);
  registered=true;
  root=new LinearLayout(this){
   private final Rect button=new Rect();
   @Override public boolean dispatchTouchEvent(MotionEvent e){
    int a=e.getActionMasked();
    boolean down=a==MotionEvent.ACTION_DOWN,contact=down||a==MotionEvent.ACTION_POINTER_DOWN;
    boolean inside=false;
    if(contact&&stop!=null&&stop.isShown()){
     stop.getDrawingRect(button);offsetDescendantRectToMyCoords(stop,button);
     button.inset(-dp(2),-dp(5));
     if(getLayoutDirection()==View.LAYOUT_DIRECTION_RTL)button.left-=dp(6);else button.right+=dp(6);
     inside=button.contains((int)e.getX(e.getActionIndex()),(int)e.getY(e.getActionIndex()));
    }
    int result=gate.touch(down,contact,a==MotionEvent.ACTION_UP||a==MotionEvent.ACTION_CANCEL,
                          inside,SystemClock.uptimeMillis());
    if(result==StopGate.STOP){
     if(!down){
      MotionEvent cancelled=MotionEvent.obtain(e);cancelled.setAction(MotionEvent.ACTION_CANCEL);
      super.dispatchTouchEvent(cancelled);cancelled.recycle();
     }
     stopNow();return true;
    }
    return result==StopGate.CONSUME||super.dispatchTouchEvent(e);
   }
   @Override protected void onWindowVisibilityChanged(int v){
    super.onWindowVisibilityChanged(v);
    if(v!=VISIBLE && mode!=IDLE){run.stop();actions.removeCallbacksAndMessages(null);post(()->{if(mode!=IDLE)cancel(null);});}
   }
   @Override public boolean dispatchKeyEvent(KeyEvent e){
    if(e.getKeyCode()==KeyEvent.KEYCODE_BACK && mode!=IDLE){
     if(e.getAction()==KeyEvent.ACTION_UP)cancel(null);
     return true;
    }
    return super.dispatchKeyEvent(e);
   }
  };
  root.setOrientation(LinearLayout.VERTICAL);
  root.setGravity(Gravity.CENTER_HORIZONTAL);
  header=new EdgeBar(this);
  header.setPadding(dp(5),dp(4),dp(5),dp(4));
  header.setBackground(Neon.frame(this));
  barWidth=Math.min(dp(348),Math.max(dp(240),wm.getCurrentWindowMetrics().getBounds().width()-dp(8)));
  root.addView(header,new LinearLayout.LayoutParams(barWidth,dp(56)));
  mic=key("Praat",MINT,DARK);mic.setContentDescription("Spreek een vraag of opdracht in");
  mic.setFilterTouchesWhenObscured(true);mic.setOnClickListener(v->helper.listen());
  first=key("AI",MUTED,Color.WHITE);second=key("Meer",MUTED,Color.WHITE);
  stop=key("■ STOP",0xffbd142a,Color.WHITE);
  first.setFilterTouchesWhenObscured(true);
  second.setFilterTouchesWhenObscured(true);
  stop.setContentDescription("Stop Live, alle tikken en swipes");
  for(TextView v:new TextView[]{mic,first,second,stop}){
   LinearLayout.LayoutParams lp=new LinearLayout.LayoutParams(0,MATCH_PARENT,1f);
   lp.setMargins(dp(2),0,dp(2),0);header.addView(v,lp);
  }
  stop.setOnClickListener(v->stopNow());
  first.setOnLongClickListener(v->{
   if(mode!=IDLE||!waitingText().isEmpty()||!stopReady())return false;
   helper.openTools(null,true);return true;
  });
  second.setOnLongClickListener(v->{
   if(mode!=IDLE||!stopReady())return false;
   dock.move();return true;
  });
  // Stop on contact, without waiting for the finger to lift.
  stop.setOnTouchListener((v,e)->{if(e.getActionMasked()==MotionEvent.ACTION_DOWN)v.performClick();return true;});
  first.setOnClickListener(v->{
   if(mode==IDLE)open(true);
   else if(mode==LIVE||mode==LIVE_PAUSE)live.primary();
   else if(mode==PICK_APPS)helper.press(true);
   else if(mode==TASK)task.pause();
   else if(mode==PAUSED)task.resume(false);
   else if(mode==WRITE)read();
   else if(mode==DRAW)review();
   else if(mode==REVIEW)play();
   else if(mode==CARD||mode==POINT)helper.press(true);
   else cancel("Gestopt");
  });
  second.setOnClickListener(v->{
   if(mode==IDLE){
    if(!waitingText().isEmpty()){open(true);return;}
    if(window(true,null,true)==null){hint("Open eerst een gewone app.");return;}
    helper.more();
   }
   else if(mode==LIVE||mode==LIVE_PAUSE)live.secondary();
   else if(mode==PICK_APPS)helper.press(false);
   else if(mode==TASK)task.pause();
   else if(mode==PAUSED)task.edit();
   else if(mode==WRITE)helper.more();
   else if(mode==DRAW){if(!plan.isEmpty())plan.remove(plan.size()-1);showCount();pad.invalidate();}
   else if(mode==REVIEW){if(typed)write();else draw();}
   else if(mode==CARD||mode==POINT)helper.press(false);
   else cancel("Gestopt");
  });
  ribbon=new TextView(this);
  ribbon.setTextSize(13);ribbon.setMaxLines(2);ribbon.setTextColor(MINT);
  ribbon.setPadding(dp(13),0,dp(9),dp(3));ribbon.setGravity(Gravity.CENTER_VERTICAL);
  ribbon.setEllipsize(TextUtils.TruncateAt.END);
  ribbon.setBackgroundColor(DARK);ribbon.setVisibility(View.GONE);
  ribbon.setContentDescription("Live voortgang. Houd ingedrukt om de balk te verplaatsen.");
  ribbon.setFilterTouchesWhenObscured(true);
  ribbon.setOnClickListener(v->{if(mode==LIVE||mode==LIVE_PAUSE)live.details();});
  ribbon.setOnLongClickListener(v->{
   if(mode!=LIVE&&mode!=LIVE_PAUSE)return false;
   liveBottom=!liveBottom;dock.measure();dock.apply(true);
   return true;
  });
  root.addView(ribbon,new LinearLayout.LayoutParams(MATCH_PARENT,dp(41)));
  body=new FrameLayout(this);
  root.addView(body,new LinearLayout.LayoutParams(MATCH_PARENT,0,1f));
  params=new WindowManager.LayoutParams(barWidth,dp(56),TYPE_ACCESSIBILITY_OVERLAY,
    FLAG_NOT_FOCUSABLE|FLAG_NOT_TOUCH_MODAL|FLAG_HARDWARE_ACCELERATED,PixelFormat.TRANSLUCENT);
  params.gravity=Gravity.TOP|Gravity.CENTER_HORIZONTAL;
  styleHeader(IDLE);
  dock.attach();
  params.setTitle("AI-knop bediening");
  if(!unlocked())root.setVisibility(View.GONE);
  try{wm.addView(root,params);}
  catch(RuntimeException e){hint("Bedieningsbalk niet beschikbaar. De dienst stopt.");close();disableSelf();}
  ModelLink.controlsChanged();
  Bubble.signal();
 }
 TextView key(String name,int bg,int fg){
  TextView v=new Neon.Key(this);v.setText(name);v.setTextSize(15);
  v.setSingleLine();v.setGravity(Gravity.CENTER);v.setTextColor(fg);
  v.setTypeface(Typeface.DEFAULT_BOLD);v.setFocusable(true);
  v.setAutoSizeTextTypeUniformWithConfiguration(11,16,1,android.util.TypedValue.COMPLEX_UNIT_SP);
  v.setBackground(Neon.tap(bg==MINT?Neon.gradient(this,MINT,Neon.BLUE,15):Neon.surface(this,bg,Neon.LINE,15)));
  v.setMinHeight(dp(46));
  v.setOutlineProvider(ViewOutlineProvider.BACKGROUND);
  return v;
 }
 private void sizeKey(TextView key,int fixed){
  LinearLayout.LayoutParams lp=(LinearLayout.LayoutParams)key.getLayoutParams();
  lp.width=dp(fixed);lp.weight=fixed==0?1:0;lp.setMargins(dp(1),0,dp(1),0);
  key.setLayoutParams(lp);
 }
 private void styleHeader(int next){
  boolean idle=next==IDLE,write=next==WRITE;
  ((Neon.Key)mic).face(Neon.MIC,"Praat",0xff10212e,MINT,0);
  ((Neon.Key)first).face(write?Neon.GO:Neon.LABEL,write?"Opdracht versturen":null,
     idle?Neon.WELL:MINT,idle?MINT:DARK,0);
  ((Neon.Key)second).face(idle||write?Neon.MORE:Neon.LABEL,idle?"Meer opties. Houd vast om de balk te verplaatsen.":write?"Meer opties":null,
     idle||write?DARK:MUTED,idle||write?Neon.FOG:Color.WHITE,0);
  ((Neon.Key)stop).face(Neon.LABEL,"Stop alle acties",0xff28171c,0xffffa6ac,0xff6e303c);
  sizeKey(mic,46);sizeKey(first,write?46:0);sizeKey(second,idle||write?44:0);sizeKey(stop,70);
  second.setVisibility(write&&barWidth<dp(365)||idle&&tucked?View.GONE:View.VISIBLE);
  mic.setVisibility((idle&&!tucked)||write||next==TASK||next==PAUSED||next==LIVE||next==LIVE_PAUSE?
    View.VISIBLE:View.GONE);
 }
 void liveStatus(String label){
  if(ModelLink.testActive())label="LOG · "+label;
  if(ribbon!=null){ribbon.setText(label);ribbon.setContentDescription(label+". Houd vast om de balk te verplaatsen.");}
 }
 void recordingChanged(){
  if(closing||params==null||root==null)return;
  boolean protect=mode==WRITE||mode==PICK_APPS||mode==CARD||mode==LIVE||mode==LIVE_PAUSE;
  params.flags=(params.flags&~FLAG_SECURE)|(protect?Recording.secure():0);
  if(input!=null&&mode==WRITE)input.setHint(Recording.visible()?"● Film · typ je opdracht…":"Je opdracht…");
  if(root.isAttachedToWindow())dock.apply(true);
 }
 void layout(int next){
  if(closing || root==null)return;
  if(mode==WRITE&&next!=WRITE){
   if(next==VERIFY&&reply==null&&direct()&&stopReady())ModelLink.typingToTask(helper);
   else helper.editorClosed();
  }
  if(mode==VERIFY&&next!=VERIFY&&next!=LIVE)helper.editorClosed();
  if(reply!=null){reply=null;helper.endInline();}
  resetStop();
  if(next!=IDLE)tucked=false;
  if(input!=null){
   helper.endDictation();
   getSystemService(InputMethodManager.class).hideSoftInputFromWindow(input.getWindowToken(),0);
   if(input.getParent()==header)header.removeView(input);
   input.clearFocus();input=null;
  }
  mode=next;
  boolean liveBar=next==LIVE||next==LIVE_PAUSE;
  boolean sheet=next==CARD||next==PICK_APPS;
  if(sheet)root.bringChildToFront(header);
  else{root.bringChildToFront(ribbon);root.bringChildToFront(body);}
  styleHeader(next);
  ribbon.setVisibility(liveBar?View.VISIBLE:View.GONE);
  if(!liveBar)ribbon.setText("");
  first.setAlpha(1f);second.setAlpha(1f);
  first.setEnabled(true);second.setEnabled(true);
  if(next==LISTEN||next==VERIFY){first.setText(next==LISTEN?"Luisteren…":"Even kijken…");second.setText("Annuleer");}
  body.removeAllViews();pad=null;
  boolean editing=next==WRITE||next==PICK_APPS;
  params.flags=FLAG_NOT_TOUCH_MODAL|FLAG_HARDWARE_ACCELERATED | (editing?0:FLAG_NOT_FOCUSABLE) | (editing||next==CARD||liveBar?Recording.secure():0);
  if(next==IDLE){idlePrompt();second.setText("Meer");}
  if(next==TASK){first.setText("Pauze");second.setText("Kijken…");}
  if(next==PAUSED){first.setText("Verder");second.setText("Wijzig");}
  if(next==LIVE){first.setText("Pauze");second.setText("Live");}
  if(next==LIVE_PAUSE){first.setText("Verder");second.setText("Wijzig");}
  if(next==PLAY){first.setText("Start…");second.setText("0 / "+plan.size());}
  if(next==REVIEW){canStart=SystemClock.uptimeMillis()+350;first.setText(command.isEmpty()?"Start · "+plan.size():"Start");second.setText("Wijzig");}
  if(next==WRITE){first.setText("Verder");second.setText("Wis");}
  if(next==DRAW){showCount();second.setText("Ongedaan");}
  if(editing)dock.measure();
  dock.apply(true);dock.changed();
  header.active(next!=IDLE);edge.mode();
 }
 void typingGlow(){if(mode==WRITE&&!closing){header.edit();edge.edit();}}
 void sendGlow(){if(mode==WRITE&&!closing){header.send();edge.send();}}
 void refreshGlow(){if(!closing&&header!=null){header.refresh();edge.refresh();}}
 // This entry point has no caller-supplied steps. It can only act inside Practice.
 boolean startTrial(Practice owner){
  if(owner==null || !owner.inFront() || instance!=this || closing || busy()
      || trialWindow!=null || !stopReady())return false;
  try{
   if(window(true)==null || !getPackageName().equals(targetPackage)
       || targetId<0 || !owner.inFront()){
    cancel(null);return false;
   }
   typed=true;command="";draft="";
   plan.clear();plan.addAll(Moves.parse(Proposal.DEMO));
   trialWindow=owner;
   canStart=0;
   play();
   if(mode==PLAY && trialWindow==owner && !closing)return true;
  }catch(RuntimeException ignored){}
  cancel(null);return false;
 }
 void endTrial(Practice owner){
  if(trialWindow==owner)cancel(null);
 }
 void cancel(String reason){
  if(!closing&&"Gestopt".equals(reason)){stopNow();return;}
  cancel(reason,false);
 }
 private void cancel(String reason,boolean done){
  side.clear();
  gate.invalidate();
  keys.stop();
  if(pointer!=null){pointer.close();pointer=null;}
  rapid=false;
  Practice end=trialWindow;trialWindow=null;
  LiveLab.disarm();live.stop();livePanel.clear();task.stop();helper.reset();
  boolean had=mode!=IDLE || !waitingText().isEmpty();
  clearPending();
  run.stop();actions.removeCallbacksAndMessages(null);plan.clear();draft="";command="";nextApp=null;
  targetId=-1; targetPackage="";field.setEmpty();targetBounds.setEmpty();
  if(had && !closing)layout(IDLE);
  if(end!=null)end.settled(done,reason);
  else if(had && reason!=null)hint(reason);
 }
 boolean stopReady(){
  Rect visible=new Rect();
  return !closing && unlocked() && root!=null && root.isAttachedToWindow()
    && stop.isShown() && stop.getWindowVisibility()==View.VISIBLE
    && stop.getGlobalVisibleRect(visible) && visible.width()>=dp(46) && visible.height()>=dp(42);
 }
 Rect protectedStop(){
  if(!stopReady())return null;
  int[] xy=new int[2];stop.getLocationOnScreen(xy);
  int margin=dp(8);
  return new Rect(xy[0]-margin,xy[1]-margin,xy[0]+stop.getWidth()+margin,xy[1]+stop.getHeight()+margin);
 }
 boolean clearOfStop(int x,int y,int u,int v){
  Rect b=protectedStop();
  return b!=null&&StopGate.clearPath(b.left,b.top,b.right,b.bottom,x,y,u,v);
 }
 boolean clearTarget(Rect box,boolean reposition){
  if(box==null)return true;
  int x=box.centerX(),y=box.centerY();
  if(clearOfStop(x,y,x,y))return true;
  if(reposition&&mode==LIVE&&stopReady()){
   liveBottom=!liveBottom;dock.measure();dock.apply(true);
  }
  return false;
 }
 static boolean allowed(String pkg){
  return !pkg.isEmpty() && !pkg.equals("android") && !pkg.equals("com.android.systemui")
   && !pkg.toLowerCase(java.util.Locale.ROOT).contains("wallet")
   && !pkg.equals("com.android.settings") && !pkg.contains("permissioncontroller")
   && !pkg.contains("packageinstaller") && !pkg.contains("keyguard");
 }
 // Only inspect a target in response to an explicit action. Never inspect event text.
 // The IME may resize the same window as the composer closes. Recalculate
 // its bounds only before the first action, never for a pending tap.
 boolean startWindow(){
  int id=targetId;String pkg=targetPackage;
  return id>=0&&window(true,null,true)!=null&&targetId==id&&pkg.equals(targetPackage);
 }
 AccessibilityNodeInfo window(boolean pin){return window(pin,null,false);}
 AccessibilityNodeInfo window(boolean pin,String expected,boolean allowKeyboard){
  if(!stopReady())return null;
  try{
   for(AccessibilityWindowInfo w:getWindows()){
    if(w.getType()==AccessibilityWindowInfo.TYPE_ACCESSIBILITY_OVERLAY)continue;
    if(w.getType()==AccessibilityWindowInfo.TYPE_INPUT_METHOD){if(allowKeyboard)continue;return null;}
    if(!w.isFocused() && !w.isActive())continue;
    if(w.getType()!=AccessibilityWindowInfo.TYPE_APPLICATION || w.isInPictureInPictureMode()
        || w.getDisplayId()!=Display.DEFAULT_DISPLAY)return null;
    AccessibilityNodeInfo node=w.getRoot();
    if(node==null || node.getPackageName()==null)return null;
    String pkg=node.getPackageName().toString();
    if(!allowed(pkg)||(expected!=null&&(!expected.equals(pkg)||Goal.sensitive(pkg))))return null;
    AccessibilityNodeInfo focus=node.findFocus(AccessibilityNodeInfo.FOCUS_INPUT);
    if(focus!=null && focus.isPassword())return null;
    Rect r=new Rect();w.getBoundsInScreen(r);
    if(pin){
     targetPackage=pkg;targetId=w.getId();targetBounds.set(r);
     WindowMetrics metrics=wm.getCurrentWindowMetrics();
     Insets in=metrics.getWindowInsets().getInsetsIgnoringVisibility(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());
     field.set(metrics.getBounds());field.inset(in.left,in.top,in.right,in.bottom);
     // Reserve the execution bar even when this request began above an IME.
     if(liveBottom&&(mode==LIVE||mode==LIVE_PAUSE))field.bottom-=dp(97)+dock.ime;
     else field.top+=dp(mode==LIVE||mode==LIVE_PAUSE?97:56);
     if(!field.intersect(r))return null;
     field.inset(dp(14),dp(12));
     if(field.width()<dp(120)||field.height()<dp(120))return null;
    }else if(targetId!=w.getId()||!pkg.equals(targetPackage)||!r.equals(targetBounds))return null;
    return node;
   }
  }catch(RuntimeException ignored){return null;}
  return null;
 }
 void open(boolean text){
  if(window(true,null,text)==null){targetId=-1;hint("Open een gewone app of het oefenscherm en sluit het toetsenbord.");return;}
  if(!text && getPackageName().equals(targetPackage) && !Practice.ready){hint("Kies eerst Zelf oefenen of open een andere app.");return;}
  typed=text;
  if(typed && !waitingText().isEmpty()){
   if(waitingText().startsWith("taak ")&&TextCommand.parse(waitingText().substring(5))!=null&&
       (getPackageName().equals(targetPackage)||targetPackage.equals("com.termux"))){
    hint("Tik eerst in een tekstvak in de doelapp en daarna op Voorstel.");return;
   }
   if(!Goal.draft(waitingText())&&((getPackageName().equals(targetPackage)&&!Practice.ready)||targetPackage.equals("com.termux"))){
    hint("Open het oefenscherm of de app waarin je de stappen wilt uitvoeren.");return;
   }
   String suggestion=pending.take(SystemClock.elapsedRealtime());
   clearPending();
   if(suggestion.isEmpty()){hint("Voorstel verlopen");return;}
   if(suggestion.startsWith("taak live ")){helper.liveGoal(suggestion.substring(10));return;}
   if(Goal.draft(suggestion)){helper.goal(suggestion.substring(5));return;}
   if(Proposal.DEMO.equals(suggestion)&&!Practice.ready){
    offer(suggestion);hint("Dit voorbeeld werkt alleen op het oefenscherm.");return;
   }
   draft=suggestion;
   plan.clear();command=Phone.navigation(draft);
   if(command.isEmpty())plan.addAll(Moves.parse(draft));
   review();
   expiry.postDelayed(()->{if(mode==REVIEW||mode==WRITE)cancel("Voorstel verlopen");},Proposal.TTL);
   return;
  }
  clearPending();
  if(typed)write();else draw();
 }
 void label(LinearLayout area,String text,int size,int color){
  TextView v=new TextView(this);v.setText(text);v.setTextColor(color);v.setTextSize(size);v.setPadding(0,dp(6),0,dp(6));area.addView(v);
 }
 void write(){helper.write();}
 void read(){
  if(input==null||mode!=WRITE||!stopReady()||helper.dictating())return;
  if(!live.asking()&&Recording.command(this,input)){draft="";return;}
  draft=input.getText().toString().trim();
  if(!draft.isEmpty())sendGlow();
  helper.submit(draft);
 }
 void draw(){
  layout(DRAW);if(closing)return;
  pad=new Pad(true);body.addView(pad);
 }
 void showCount(){first.setText("Klaar · "+plan.size());}
 void runOrReview(boolean submitted){
  if(!submitted||!allApps()||trialWindow!=null||!DirectAccess.quick(command,plan)||
     command.isEmpty()&&(Live.blocked(targetPackage,"App")||getPackageName().equals(targetPackage))){
   review();return;
  }
  armDirect(command.isEmpty()?"Bewegen…":"Openen…",()->{
   if(!allApps()||!DirectAccess.quick(command,plan)){cancel("Opdracht gewijzigd");return;}
   if(command.isEmpty()&&plan.size()==1&&plan.get(0).label!=null){
    directLabel(plan.get(0).label);return;
   }
   canStart=0;play();
  });
 }
 private void directLabel(String name){
  AccessibilityNodeInfo root=window(false,null,true),target=null;
  if(root!=null&&Live.standard(name)!=null){
   for(AccessibilityNodeInfo n:root.findAccessibilityNodeInfosByText(name)){
    if(n.getWindowId()!=targetId||!targetPackage.contentEquals(String.valueOf(n.getPackageName()))||
       !n.isVisibleToUser()||!n.isEnabled()||!n.isClickable()||n.isCheckable()||n.isEditable()||LiveScreen.secret(n))continue;
    String t=PhoneUI.label(n.getText()),d=PhoneUI.label(n.getContentDescription());
    if(!name.equalsIgnoreCase(t.isEmpty()?d:t)||!d.isEmpty()&&!name.equalsIgnoreCase(d))continue;
    if(target!=null){cancel("Meerdere knoppen met die naam.");return;}
    target=n;
   }
  }
  if(target==null||!target.refresh()||!stopReady()||window(false,null,true)==null||
     !target.isVisibleToUser()||!target.isEnabled()||!target.isClickable()||target.isCheckable()||
     target.isEditable()||LiveScreen.secret(target)||target.getWindowId()!=targetId){
   cancel("Geen unieke zichtbare knop gevonden.");return;
  }
  Rect r=new Rect();target.getBoundsInScreen(r);
  String t=PhoneUI.label(target.getText()),d=PhoneUI.label(target.getContentDescription());
  if(!name.equalsIgnoreCase(t.isEmpty()?d:t)||!d.isEmpty()&&!name.equalsIgnoreCase(d)||
     !field.contains(r.centerX(),r.centerY())||!clearTarget(r,false)||!stopReady()){
   cancel("Knop gewijzigd of afgedekt.");return;
  }
  cancel(target.performAction(AccessibilityNodeInfo.ACTION_CLICK)?null:"Knop reageert niet.");
 }
 void review(){
  if(plan.isEmpty() && command.isEmpty()){hint("Tik of veeg eerst in het vlak.");return;}
  layout(REVIEW);if(closing)return;
  pad=new Pad(false);body.addView(pad);
  if(typed){
   TextView summary=new TextView(this);
   String title=nextApp==null?(command.isEmpty()?"Doel  ·  "+targetPackage:
       Phone.navTitle(command).isEmpty()?"Opdracht":Phone.navTitle(command)):"Open "+nextApp.label;
   summary.setText(title+"\n"+(nextApp!=null?nextApp.pkg:draft));summary.setTextColor(Color.WHITE);summary.setTextSize(15);
   summary.setPadding(dp(12),dp(6),dp(12),dp(6));summary.setBackgroundColor(0xe5102737);
   ScrollView box=new ScrollView(this);box.addView(summary);
   body.addView(box,new FrameLayout.LayoutParams(MATCH_PARENT,Math.max(dp(50),field.height()/4),Gravity.TOP));
  }
 }
 void play(){
  if(SystemClock.uptimeMillis()<canStart)return;
  if(!command.isEmpty() && stopReady()){
   if(window(false)==null){cancel("Het scherm veranderde. Geef de opdracht opnieuw.");return;}
   String selected=command;Phone.Entry app=nextApp;cancel(null);
   if(!stopReady())return;
   boolean ok;
   try{
    switch(selected){
     case "app":ok=PhoneApps.start(this,app);break;
     case "back":ok=performGlobalAction(GLOBAL_ACTION_BACK);break;
     case "recent":ok=performGlobalAction(GLOBAL_ACTION_RECENTS);break;
     case "quick":ok=performGlobalAction(GLOBAL_ACTION_QUICK_SETTINGS);break;
     case "shade":ok=performGlobalAction(GLOBAL_ACTION_NOTIFICATIONS);break;
     default:ok=Speak.launch(this,selected);
    }
   }catch(RuntimeException e){ok=false;}
   if(!ok)hint("Deze actie is niet beschikbaar");
   return;
  }
  if(!stopReady() || plan.isEmpty()){cancel("Geen veilige start mogelijk");return;}
  for(Moves.Step item:plan)if(item.label!=null && item.label.trim().isEmpty()){cancel("Naam ontbreekt");return;}
  long token=run.begin(plan);
  layout(PLAY);if(closing)return;
  rapid=trialWindow==null&&direct();
  if(trialWindow==null){
   pointer=new TaskCursor(this);
   if(!pointer.attach()){cancel("Aanwijzer niet beschikbaar.");return;}
  }
  deadline=SystemClock.elapsedRealtime()+30000;
  actions.postDelayed(()->step(token),Moves.arm(rapid));
 }
 int px(float x){return field.left+Math.round(x*(field.width()-1));}
 int py(float y){return field.top+Math.round(y*(field.height()-1));}
 int[] named(AccessibilityNodeInfo node,String name){
  int[] found=null;
  for(AccessibilityNodeInfo hit:node.findAccessibilityNodeInfosByText(name)){
   if(hit.isPassword()||!hit.isVisibleToUser()||!hit.isEnabled()||hit.getWindowId()!=targetId)continue;
   if(!matches(hit.getText(),name)&&!matches(hit.getContentDescription(),name))continue;
   AccessibilityNodeInfo control=hit;
   for(int i=0;i<4 && control!=null && !control.isClickable();i++)control=control.getParent();
   if(control==null||!control.isClickable()||control.isPassword()||!control.isEnabled()||!control.isVisibleToUser())continue;
   Rect box=new Rect();hit.getBoundsInScreen(box);
   if(box.isEmpty()||!field.contains(box.centerX(),box.centerY()))return null;
   if(found!=null && (found[0]!=box.centerX()||found[1]!=box.centerY()))return null;
   found=new int[]{box.centerX(),box.centerY()};
  }
  return found;
 }
 boolean matches(CharSequence value,String name){return value!=null && name.equalsIgnoreCase(value.toString().trim());}
 private void finishStep(long token,int pos){
  if(!run.current(token)||run.index!=pos)return;
  int gap=Moves.gap(plan.get(pos),rapid);
  if(!run.finish(token,pos,true)){cancel("Reeks klaar",true);return;}
  actions.postDelayed(()->step(token),gap);
 }
 void step(long token){
  if(!run.current(token))return;
  AccessibilityNodeInfo node=window(false);
  int pos=run.index;
  boolean safe=node!=null && (!getPackageName().equals(targetPackage)||Practice.ready) && SystemClock.elapsedRealtime()<=deadline;
  Moves.Step item=run.take(token,safe);
  if(!safe){cancel("Gestopt • doelvenster niet beschikbaar");return;}
  if(item==null)return;
  try{
   int x=px(item.x),y=py(item.y),u=px(item.u),v=py(item.v);
   if(item.label!=null){
    int[] at=named(node,item.label);
    if(at==null){cancel("Geen unieke zichtbare knop gevonden");return;}
    x=u=at[0];y=v=at[1];
   }
   if(trialWindow!=null){
    if(!item.tap()){
     Rect b=trialWindow.swipeBounds();
     x=u=b.centerX();y=b.top+b.height()*3/4;v=b.top+b.height()/4;
    }
    if(!getPackageName().equals(targetPackage) || !trialWindow.covers(item.tap(),x,y,u,v)){
     cancel("Gestopt omdat het oefenvlak niet meer zichtbaar is.");return;
    }
   }
   int[] origin=new int[2];header.getLocationOnScreen(origin);
   if((item.label!=null && window(false)==null) || !field.contains(x,y)||!field.contains(u,v)||Math.min(y,v)<=origin[1]+header.getHeight()
      ||!clearOfStop(x,y,u,v)||!run.current(token)||!Bubble.clearPath(x,y,u,v)){
    cancel("Gestopt • verplaats de AI-knop of kies een plek binnen het vlak");return;
   }
   int duration=Moves.duration(item,rapid);
   if(pointer!=null)pointer.gesture(x,y,u,v,duration);
   Path path=new Path();path.moveTo(x,y);if(!item.tap())path.lineTo(u,v);
   GestureDescription g=new GestureDescription.Builder().addStroke(new GestureDescription.StrokeDescription(
       path,0,duration)).build();
   final Practice exercise=trialWindow;
   final Trial.Step receipt=exercise==null?null:exercise.prepare(pos);
   if(exercise!=null && receipt==null){cancel("Oefenscherm niet beschikbaar");return;}
   first.setText(item.tap()?"Tikken":"Swipen");second.setText((pos+1)+" / "+run.size());
   Runnable watchdog=()->{
    if(run.current(token)&&run.index==pos)cancel("Geen reactie van Android");
   };
   GestureResultCallback result=new GestureResultCallback(){
    boolean answered;
    public void onCompleted(GestureDescription ignored){
     if(answered||!run.current(token)||run.index!=pos)return;
     answered=true;actions.removeCallbacks(watchdog);
     if(exercise==null){finishStep(token,pos);return;}
     if(trialWindow!=exercise || !stopReady()){
      cancel("De proef is onderbroken.");return;
     }
     exercise.dispatched(receipt,()->finishStep(token,pos));
    }
    public void onCancelled(GestureDescription ignored){
     if(!answered && run.current(token) && run.index==pos)cancel("Onderbroken");
    }
   };
   if(!dispatchGesture(g,result,actions)){cancel("Android weigerde de beweging");return;}
   actions.postDelayed(watchdog,2200);
  }catch(RuntimeException e){cancel("Beweging afgebroken");}
 }
 @Override public void onAccessibilityEvent(AccessibilityEvent e){
  DeviceCheck.event(e);
  if(e.getEventType()==AccessibilityEvent.TYPE_WINDOWS_CHANGED||e.getEventType()==AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED)dock.changed();
  if(live.active()){live.event(e);return;}
  if(mode==TASK||mode==PAUSED){task.event(e);return;}
  if(mode==IDLE || closing || targetId<0)return;
  if(mode!=LISTEN && mode!=VERIFY && e.getEventType()==AccessibilityEvent.TYPE_WINDOWS_CHANGED && e.getWindowId()==targetId &&
    (e.getWindowChanges() & (AccessibilityEvent.WINDOWS_CHANGE_REMOVED|(mode==PLAY?AccessibilityEvent.WINDOWS_CHANGE_BOUNDS:0)))!=0){
    cancel("Gestopt • venster gewijzigd");return;
  }
  if(mode==PLAY && e.getEventType()==AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED &&
    e.getWindowId()!=targetId && !keys.keyboardEvent(e.getWindowId())&&
    !getPackageName().contentEquals(e.getPackageName()==null?"":e.getPackageName())){
   cancel("Gestopt • ander venster");
  }
 }
 public void onInterrupt(){DeviceCheck.stop();ModelLink.forgetImages();cancel(null);}
 public void onConfigurationChanged(Configuration c){
  super.onConfigurationChanged(c);cancel(null);
  if(!closing && header!=null && wm!=null && params!=null){
   dock.measure();layout(IDLE);
  }
 }
 void close(){
  if(closing)return;
  Recording.off();
  closing=true;cancel(null);helper.destroy();mode=IDLE;
  if(registered){unregisterReceiver(screen);registered=false;}
  edge.clear();
  if(root!=null)dock.close();
  feedback.removeCallbacksAndMessages(null);
  if(root!=null&&root.isAttachedToWindow())wm.removeViewImmediate(root);
  if(instance==this)instance=null;
  ModelLink.controlsChanged();
  Bubble.signal();
 }
 public boolean onUnbind(Intent i){close();return super.onUnbind(i);}
 public void onDestroy(){close();super.onDestroy();}
 final class Pad extends View {
  final Paint p=new Paint(Paint.ANTI_ALIAS_FLAG);
  final boolean editing;
  float sx,sy,ex,ey;
  boolean finger;
  final int[] loc=new int[2];
  Pad(boolean draw){super(Controls.this);editing=draw;setBackgroundColor(0x43041420);setClickable(true);}
  void badge(Canvas c,String s,float x,float y,int bg,int color){
   p.setStyle(Paint.Style.FILL);p.setTextAlign(Paint.Align.CENTER);p.setTextSize(dp(14));p.setFakeBoldText(true);
   float half=p.measureText(s)/2+dp(8);
   p.setColor(bg);c.drawRoundRect(x-half,y-dp(13),x+half,y+dp(13),dp(10),dp(10),p);
   p.setColor(color);c.drawText(s,x,y+dp(5),p);
  }
  void mark(Canvas c,int n,float x,float y,float u,float v){
   p.setColor(MINT);p.setStrokeWidth(dp(4));p.setStyle(Paint.Style.STROKE);
   if(x!=u||y!=v){
    c.drawLine(x,y,u,v,p);double a=Math.atan2(v-y,u-x);
    for(double d:new double[]{a+.55,a-.55})c.drawLine(u,v,u-(float)Math.cos(d)*dp(16),v-(float)Math.sin(d)*dp(16),p);
   }else c.drawCircle(x,y,dp(22),p);
   badge(c,String.valueOf(n),x,y,MINT,DARK);
  }
  @Override protected void onDraw(Canvas c){
   super.onDraw(c);if(field.isEmpty()||!command.isEmpty())return;
   getLocationOnScreen(loc);c.save();c.translate(-loc[0],-loc[1]);
   p.setStyle(Paint.Style.STROKE);p.setColor(0xbbffffff);p.setStrokeWidth(dp(1));c.drawRect(field,p);
   for(int i=1;i<4;i++){
    if(i<3)c.drawLine(px(i/3f),field.top,px(i/3f),field.bottom,p);
    c.drawLine(field.left,py(i/4f),field.right,py(i/4f),p);
   }
   for(int i=1;i<=12;i++){
    Moves.Step a=Moves.cell(i);
    badge(c,""+i,px(a.x),py(a.y),0xa9102737,Color.WHITE);
   }
   int n=0;
   for(Moves.Step a:plan){
    n++;if(a.label==null)mark(c,n,px(a.x),py(a.y),px(a.u),py(a.v));
   }
   if(finger)mark(c,n+1,sx,sy,ex,ey);
   c.restore();
   if(!editing && typed)return;
   String summary=editing?"Tik of veeg om te tekenen":"Controleer de gemarkeerde reeks";
   p.setTextSize(dp(14));p.setFakeBoldText(true);
   int end=p.breakText(summary,true,Math.max(1,getWidth()-dp(48)),null);
   badge(c,summary.substring(0,end)+(end<summary.length()?"…":""),getWidth()/2f,dp(18),DARK,Color.WHITE);
  }
  float nx(float x){return (x-field.left)/(field.width()-1);}
  float ny(float y){return (y-field.top)/(field.height()-1);}
  @Override public boolean onTouchEvent(MotionEvent e){
   if(!editing||mode!=DRAW)return true;
   float x=Math.round(e.getRawX()),y=Math.round(e.getRawY());
   if(e.getPointerCount()>1||!field.contains((int)x,(int)y)){finger=false;invalidate();return true;}
   switch(e.getActionMasked()){
    case MotionEvent.ACTION_DOWN:
     if(plan.size()>=Moves.MAX){hint("Maximaal 12 stappen");return true;}
     sx=ex=x;sy=ey=y;finger=true;break;
    case MotionEvent.ACTION_MOVE:ex=x;ey=y;break;
    case MotionEvent.ACTION_UP:
     if(finger){
      if(Math.hypot(x-sx,y-sy)<dp(16))plan.add(Moves.tap(nx(sx),ny(sy)));
      else plan.add(new Moves.Step(nx(sx),ny(sy),nx(x),ny(y)));
      showCount();
     }
     finger=false;break;
    case MotionEvent.ACTION_CANCEL:finger=false;break;
   }
   invalidate();return true;
  }
 }
}
