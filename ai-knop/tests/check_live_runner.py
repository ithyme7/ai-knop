"""Compile the real LiveScreen and LiveAgent, using a local deterministic
Android clock, synthetic node tree and in-memory model transport."""
from check_task_runner import stubs as base,src,sp,tempfile,Path
stubs=base.copy()
def add(name,source):
    stubs[name]=stubs[name].rstrip()[:-1]+source+'}'
def rep(name,a,b):
    assert a in stubs[name]
    stubs[name]=stubs[name].replace(a,b)
# A Handler only removes its own pending posts. The screenshot callback
# belongs to a different Handler and can arrive after Live has been stopped.
rep('android.os.Handler','work.clear();','removeCallbacks(null);')
rep('android.os.Handler','add(job);','add(new Job(this,job));')
add('android.os.Handler','''
 public static Handler createAsync(Looper looper){return new Handler(looper);}
 static class Job implements Runnable{
    Handler owner;Runnable work;Job(Handler h,Runnable r){owner=h;work=r;}public void run(){work.run();}
 }
 public void post(Runnable r){postDelayed(r,1);}
 public void removeCallbacks(Runnable r){
    for(java.util.List<Runnable> jobs:work.values())jobs.removeIf(j->((Job)j).owner==this&&(r==null||((Job)j).work==r));
 }
 public static void resetAll(){work.clear();}
''')
add('android.graphics.Rect','''public Rect(int x,int y,int u,int v){left=x;top=y;}
public int width(){return 1024;}public int height(){return 1800;}
public String flattenToString(){return left+" "+top;}''')
add('android.text.InputType','''public static final int TYPE_MASK_VARIATION=4080,TYPE_MASK_CLASS=15,
 TYPE_TEXT_VARIATION_NORMAL=0,TYPE_TEXT_VARIATION_SHORT_MESSAGE=64,TYPE_TEXT_VARIATION_LONG_MESSAGE=80,TYPE_TEXT_VARIATION_WEB_EDIT_TEXT=160,
 TYPE_CLASS_TEXT=1,TYPE_TEXT_VARIATION_PASSWORD=128,TYPE_TEXT_VARIATION_WEB_PASSWORD=224,
 TYPE_TEXT_VARIATION_VISIBLE_PASSWORD=144,TYPE_CLASS_NUMBER=2,TYPE_NUMBER_VARIATION_PASSWORD=16;''')
node='android.view.accessibility.AccessibilityNodeInfo'
add('android.os.Bundle','''public int a,b;
private java.util.HashMap<String,Integer> props=new java.util.HashMap<>();
public boolean offscreen;
public boolean getBoolean(String k,boolean def){return k.equals("AccessibilityNodeInfo.offscreen")?offscreen:def;}
public int getInt(String k,int def){return props.getOrDefault(k,def);}
public void putInt(String k,int x){props.put(k,x);if(k.equals("start"))a=x;else b=x;}''')
add(node,'''public static final int ACTION_SET_SELECTION=8,ACTION_COPY=9,ACTION_PASTE=10,FOCUS_INPUT=1;
 public static final String ACTION_ARGUMENT_SELECTION_START_INT="start",ACTION_ARGUMENT_SELECTION_END_INT="end";
 public int type=0,start,end,limit=-1,copies,pastes;
 public boolean focused,raceFalse,showingHint,heading;
 public boolean isHeading(){return heading;}
 public String getViewIdResourceName(){return "";}
 public boolean isFocused(){return focused;}
 public int getTextSelectionStart(){return start;}
 public int getTextSelectionEnd(){return end;}
 public int getMaxTextLength(){return limit;}
 public AccessibilityNodeInfo findFocus(int k){for(AccessibilityNodeInfo n:children)if(n.focused)return n;return null;}''')
rep(node,'getInputType(){return 0;','getInputType(){return type;')
rep(node,'isShowingHintText(){return false;','isShowingHintText(){return showingHint;')
rep(node,'writes++;return true;', 'writes++;return !raceFalse;')
rep(node,'ACTION_SET_TEXT=new AccessibilityAction(),','ACTION_PASTE=new AccessibilityAction(),ACTION_COPY=new AccessibilityAction(),ACTION_SET_SELECTION=new AccessibilityAction(),ACTION_SET_TEXT=new AccessibilityAction(),')
rep(node,'return Arrays.asList(AccessibilityAction.ACTION_SET_TEXT,','return Arrays.asList(AccessibilityAction.ACTION_PASTE,AccessibilityAction.ACTION_COPY,AccessibilityAction.ACTION_SET_SELECTION,AccessibilityAction.ACTION_SET_TEXT,')
rep(node,'if(a!=ACTION_SET_TEXT)return false;', 'if(refuse)return false;if(a==ACTION_SET_SELECTION){start=b.a;end=b.b;return true;}if(a!=ACTION_SET_TEXT)return false;')
rep(node,'if(a==ACTION_CLICK)clicks++;','if(a==ACTION_COPY){copies++;return true;}if(a==ACTION_PASTE){pastes++;return true;}if(a==ACTION_CLICK)clicks++;')
rep(node,'getContentDescription(){return "";}','getContentDescription(){return detail;} public String detail="";')
add(node,'''public static final int ACTION_SCROLL_BACKWARD=4;
 public boolean sensitive,stale,refuse;
 public boolean isAccessibilityDataSensitive(){return sensitive;}''')
rep(node,'ACTION_SET_TEXT=new AccessibilityAction(),','ACTION_SCROLL_BACKWARD=new AccessibilityAction(),ACTION_SET_TEXT=new AccessibilityAction(),')
add(node,'public Runnable onRefresh;')
rep(node,'refresh(){return shown;','refresh(){if(onRefresh!=null)onRefresh.run();return !stale&&(shown||extras.offscreen||inverted);')
rep(node,'public static class AccessibilityAction{','''public static class AccessibilityAction{
 public static final AccessibilityAction ACTION_IME_ENTER=new AccessibilityAction();
 public static final AccessibilityAction ACTION_SHOW_ON_SCREEN=new AccessibilityAction();
 public static final AccessibilityAction ACTION_SCROLL_LEFT=new AccessibilityAction(),ACTION_SCROLL_RIGHT=new AccessibilityAction();
 public static final AccessibilityAction ACTION_SCROLL_UP=new AccessibilityAction(),ACTION_SCROLL_DOWN=new AccessibilityAction();
 public static final AccessibilityAction ACTION_PAGE_LEFT=new AccessibilityAction(),ACTION_PAGE_RIGHT=new AccessibilityAction();
 public static final AccessibilityAction ACTION_PAGE_UP=new AccessibilityAction(),ACTION_PAGE_DOWN=new AccessibilityAction();
 public int getId(){return this==ACTION_IME_ENTER?91:this==ACTION_SHOW_ON_SCREEN?92:this==ACTION_PAGE_UP?93:this==ACTION_PAGE_DOWN?94:0;}
 public CharSequence getLabel(){return this==ACTION_IME_ENTER?imeLabel:"";}
 }'''.replace('\n }',''))
add(node,'''public static String imeLabel="Search";
 public Object range; public Object getRangeInfo(){return range;}
 public String role="android.widget.TextView";public CharSequence getClassName(){return role;}
 public AccessibilityNodeInfo parent;
 public boolean lastBack; public int backs;
 public boolean canBack,atEnd,paged,clipped,inverted,side,sidePage,vertical;public int lower=780;
 public android.os.Bundle extras=new android.os.Bundle();
 public android.os.Bundle getExtras(){return extras;}
 public boolean ime,offerShow,rejectShow;public int enters,keyAttempts,shows;
 public Runnable onShow;
 private java.util.List<AccessibilityAction> withIME(java.util.List<AccessibilityAction> list){
  if(ime||offerShow||canBack||atEnd||paged||side||sidePage||vertical)list=new java.util.ArrayList<>(list);
  if(side)list.add(AccessibilityAction.ACTION_SCROLL_RIGHT);
  if(sidePage)list.add(AccessibilityAction.ACTION_PAGE_LEFT);
  if(vertical)list.add(AccessibilityAction.ACTION_SCROLL_DOWN);
  if(canBack)list.add(AccessibilityAction.ACTION_SCROLL_BACKWARD);
  if(paged){list.add(AccessibilityAction.ACTION_PAGE_UP);list.add(AccessibilityAction.ACTION_PAGE_DOWN);}
  if(atEnd)list.remove(AccessibilityAction.ACTION_SCROLL_FORWARD);
  if(ime)list.add(AccessibilityAction.ACTION_IME_ENTER);
  if(offerShow)list.add(AccessibilityAction.ACTION_SHOW_ON_SCREEN);
  return list;
 }''')
rep(node,'else if(a==ACTION_SCROLL_FORWARD)swipes++;','else if(a==ACTION_SCROLL_FORWARD||a==ACTION_SCROLL_BACKWARD){lastBack=a==ACTION_SCROLL_BACKWARD;if(lastBack)backs++;swipes++;}')
rep(node,'getParent(){return null;','getParent(){return parent;')
rep(node,'getActionList(){return Arrays.asList(','getActionList(){return withIME(Arrays.asList(')
rep(node,'AccessibilityAction.ACTION_SET_TEXT,AccessibilityAction.ACTION_SCROLL_FORWARD);','AccessibilityAction.ACTION_SET_TEXT,AccessibilityAction.ACTION_SCROLL_FORWARD));')
rep('android.graphics.Rect','Rect(Rect r){left=r.left;top=r.top;}','Rect(Rect r){left=r.left;top=r.top;right=r.right;bottom=r.bottom;}')
add('android.graphics.Rect','public int right=500,bottom=780;boolean clipped;public void clip(){clipped=true;bottom=top;}public void invert(int y){clipped=true;bottom=y;}')
rep('android.graphics.Rect','isEmpty(){return false;', 'isEmpty(){return clipped;')
rep(node,'b.top=rect.top;b.left=rect.left;', 'b.top=rect.top;b.left=rect.left;if(b.top<0)b.bottom=b.top+40;if(clipped)b.clip();if(inverted)b.invert(lower);')
rep(node,'if(a==ACTION_CLICK)clicks++;','if(a==91){keyAttempts++;if(refuse)return false;enters++;return true;}if(a==ACTION_CLICK)clicks++;')
rep(node,'if(a==ACTION_CLICK)clicks++;','if(refuse)return false;if(a==92){shows++;if(rejectShow)return false;if(onShow!=null)onShow.run();return true;}if(a==ACTION_CLICK)clicks++;')
add('nl.lokaal.aiknop.TaskCursor','void aim(android.graphics.Rect r,boolean fast){aim(r);}')
add('android.view.accessibility.AccessibilityEvent','''public static final int TYPE_WINDOWS_CHANGED=4194304; public long getEventTime(){return android.os.Handler.t;} public static final int TYPE_WINDOW_CONTENT_CHANGED=2,
 TYPE_VIEW_SCROLLED=4,TYPE_VIEW_CLICKED=8;public int getWindowId(){return 2;}public CharSequence getClassName(){return "android.view.View";}''')
add('android.view.accessibility.AccessibilityEvent','''public static AccessibilityEvent obtain(AccessibilityEvent e){return e;}
 public void recycle(){}public AccessibilityNodeInfo getSource(){return null;}
 public int getScrollY(){return -1;}public int getMaxScrollY(){return -1;}
 public int getScrollDeltaY(){return 0;}public int getFromIndex(){return -1;}
 public int getToIndex(){return -1;}public int getItemCount(){return -1;}''')
stubs['android.os.Build']='public class Build{public static class VERSION{public static final int SDK_INT=36;}}'
stubs['android.accessibilityservice.AccessibilityService']='public class AccessibilityService{public static final int GLOBAL_ACTION_BACK=1;}'
stubs['android.accessibilityservice.AccessibilityServiceInfo']='public class AccessibilityServiceInfo{public int eventTypes=1;}'
stubs['org.json.JSONException']='public class JSONException extends Exception{}'
stubs['org.json.JSONObject']='public class JSONObject extends java.util.HashMap<String,Object>{}'
stubs['org.json.JSONObject']='''public class JSONObject{
 public static final Object NULL=new Object();
 public java.util.Map<String,Object> fields=new java.util.HashMap<>();
 public JSONObject put(String k,Object v){fields.put(k,v);return this;}
 public String toString(){return fields.toString();}
}'''
stubs['org.json.JSONArray']='public class JSONArray extends java.util.ArrayList<Object>{public JSONArray put(Object x){add(x);return this;}}'
p='nl.lokaal.aiknop.'
c=p+'Controls'
rep('android.net.Uri','public static Uri parse(String v){return new Uri();}', '''public String raw;
 public static Uri parse(String v){Uri u=new Uri();u.raw=v;return u;}''')
rep('android.net.Uri','encode(String v){return v;}','encode(String v){return v.replace(" ","%20");}')
rep('android.content.Intent','public Intent(String a,android.net.Uri u){action=a;}',
    'public String url;public Intent(String a,android.net.Uri u){action=a;url=u.raw;}')
add(c,'android.content.Intent launched;')
rep(c,'intents++;root.pkg=i.pkg;','intents++;launched=i;root.pkg=i.pkg;')
add(c,'''java.util.Map<String,Integer> memory=new java.util.HashMap<>();
 MenuMemory.Store menus(){return new MenuMemory.Store(){
  public void put(String key,int via){memory.put(key,via);}
  public int read(String key){return memory.getOrDefault(key,0);}
  public void remove(String key){memory.remove(key);}
 };}
''')
add(c,'boolean enabled=true;boolean direct(){return enabled;}boolean allApps(){return enabled;}boolean autoImage(){return enabled;}boolean startWindow(){return window(false,null,true)!=null;}')
add(c,'''int drops;boolean clearCachedSubtree(android.view.accessibility.AccessibilityNodeInfo node){drops++;return true;}
 boolean stopOverlap,canMove=true;
 boolean clearTarget(android.graphics.Rect r,boolean move){
  if(r==null||!stopOverlap)return true;
  if(move&&canMove)stopOverlap=false;
  return false;
 }''')
rep(c,'final TaskRunner task=new TaskRunner(this);','final LiveAgent live=new LiveAgent(this);')
rep(c,'task.stop();','live.stop();')
rep(c,'static class Helper{void editGoal(){}}','''class Helper{
 void liveQuiet(){}void liveRead(String m){}
 void liveDetails(String g,String m,Runnable resume,Runnable edit){mode=7;approval=resume;}
 void liveReview(String a,String b,Runnable ok){mode=7;approval=ok;}
 void liveQuestion(String q){mode=7;status=q;}
 void liveVision(String a,String b,Runnable ok,Runnable remember){mode=7;approval=ok;keep=remember;}
 void liveResult(String g,String m,boolean yes,int n,int t,int seconds,boolean audio,boolean demo,String fact,boolean model){mode=7;result=yes;steps=n;basis=fact;inference=model;}
 void liveEdit(String g){}void liveGoal(String g){}
 void liveContinue(String text,Live.Prior context){nextText=text;nextContext=context;}
}''')
add(c,'''static final int LIVE=11,LIVE_PAUSE=12;
 String nextText;Live.Prior nextContext;
 int dp(int d){return d;}int steps;boolean liveBottom,result,inference;String basis="";
 Runnable approval,keep;String status="";
 final android.graphics.Rect targetBounds=new android.graphics.Rect();
 final android.accessibilityservice.AccessibilityServiceInfo si=new android.accessibilityservice.AccessibilityServiceInfo();
 android.accessibilityservice.AccessibilityServiceInfo getServiceInfo(){return si;}
 void setServiceInfo(android.accessibilityservice.AccessibilityServiceInfo i){}
 void liveStatus(String label){status=label;}
 boolean performGlobalAction(int v){return true;}''')
add('android.graphics.Rect','''public static boolean intersects(Rect a,Rect b){
    return a.left<b.right&&b.left<a.right&&a.top<b.bottom&&b.top<a.bottom;
}''')
stubs[p+'Frames']='''class Frames {
 boolean cleared;int windowWidth=1024,windowHeight=1800;
 java.util.List<byte[]> images=new java.util.ArrayList<>();
 Frames(){images.add(new byte[]{1,2,3});}
 void clear(){cleared=true;for(byte[] b:images)java.util.Arrays.fill(b,(byte)0);images.clear();}
}'''
stubs[p+'LiveImage']='''class LiveImage{
 interface Callback{void done(Frames f,int[] sample,String problem);}
 static boolean available(Controls c){return true;}
 static Frames frame;static Runnable onTake;static int calls,temporary;
 static String error; static int lag;
 static void take(Controls c,int t,android.graphics.Rect b,java.util.List<android.graphics.Rect> masks,Runnable acquired,Callback cb){
   calls++;frame=new Frames();if(onTake!=null)onTake.run();
   if(error==null&&temporary<=0)acquired.run();
   Frames result=frame;String err=temporary-->0?"Android verwerkt het vensterbeeld nog.":error;
   if(lag>0)new android.os.Handler(android.os.Looper.getMainLooper()).postDelayed(()->cb.done(result,new int[640],err),lag);
   else cb.done(result,new int[640],err);
 }
}'''
stubs[p+'LiveLab']='''class LiveLab{
 static boolean longTest(){return false;}
 static boolean detouring(){return false;}static int actions(){return 2;}
 static boolean ready(){return true;}static boolean solved(){return true;}
 static boolean quick(){return false;}static boolean permitted(boolean image,String goal){return true;}static boolean accepts(String l){return true;}static void result(boolean ok,int count,int secs){}static void stopped(){}
}'''
stubs[p+'ModelLink']='''class ModelLink{
 static DirectAccess grants=new DirectAccess();
 static DirectAccess approvals(){return grants;}
 interface Step{void done(Live.Decision d,String error);}
 static Step reply;static String status,params;
 static int calls,count;static boolean connected=true;
 static boolean live(){return connected;}
 static boolean continuable=true;static String lastId;static int tick;
 static org.json.JSONObject packet;
 static boolean canContinue(String run){return connected&&continuable;}
 static boolean testing=false;
 static boolean testActive(){return testing;}
 static int phase;static long[] times;
 static final RunSignals signals=new RunSignals();
 static void signal(long ms,int app,int event){signals.add(ms,app,event);}
 static void phase(int code){phase=code;}
 static void measure(String report,int n,long elapsed,int requests,int scans,long[] timing){
  if(java.util.Arrays.stream(timing).sum()!=elapsed)throw new AssertionError("timing");
  times=timing;stop(report,n);
 }
 static void stop(String report,int n){status=report;count=n;}
 static void decide(org.json.JSONObject p,Frames f,String id,int tick,Step call){
  calls++;packet=p;params=p.toString();reply=call;lastId=id;ModelLink.tick=tick;
  // JOURNEY_REPLY
 }
}'''
stubs[p+'Immediate']='''class Immediate extends java.util.concurrent.AbstractExecutorService {
 public boolean isShutdown(){return false;}public void shutdown(){}
 public java.util.List<Runnable> shutdownNow(){return null;}public boolean isTerminated(){return false;}
 public boolean awaitTermination(long time,java.util.concurrent.TimeUnit unit){return true;}
 public void execute(Runnable r){r.run();}
}'''
import sys
detour='--detour' in sys.argv
draft='--draft' in sys.argv
long_route='--itinerary' in sys.argv
field='--field' in sys.argv
journey=draft or detour or long_route or field or '--journey' in sys.argv
if journey:
    if detour:
        rep(p+'LiveLab','detouring(){return false;}static int actions(){return 2;}','detouring(){return true;}static int actions(){return 3;}')
        rep(p+'LiveLab','accepts(String l){return true;}','accepts(String l){return TestDetour.exercise.accepts(l);}')
        rep(p+'LiveLab','solved(){return true;}','solved(){return TestDetour.exercise.page()==2;}')
    elif long_route:
        rep(p+'PhoneApps','c.root.pkg=item.pkg;','c.root.pkg=item.pkg;TestItinerary.launch(item.pkg);')
    elif field:
        rep(p+'PhoneApps','c.root.pkg=item.pkg;','c.root.pkg=item.pkg;TestField.launch(item.pkg);')
    elif not draft:
        rep(p+'PhoneApps','c.root.pkg=item.pkg;','c.root.pkg=item.pkg;TestLiveJourney.launch(item.pkg);')
        rep(c,'root.text=i.query;','root.text=i.query;TestLiveJourney.search(i.query);')
    rep(p+'ModelLink','// JOURNEY_REPLY',r"""
        String s=id+"\t"+tick+"\t"+p.fields.get("goal")+"\t"+p.fields.get("last")+"\t"+p.fields.get("current");
        for(Object obj:(org.json.JSONArray)p.fields.get("options")){
            org.json.JSONObject o=(org.json.JSONObject)obj;
            s+="\t"+o.fields.get("type")+":"+o.fields.get("label");
        }
        System.out.println(s);System.out.flush();
    """)
if long_route or field:
    rep(p+'ModelLink','System.out.println(s);System.out.flush();',r"""
        byte[] frame=signals.frame(Boolean.TRUE.equals(p.fields.get("advancedScroll"))?
            "{\"kind\":\"step\",\"advancedScroll\":true}":"{\"kind\":\"step\"}");
        String slot=LinkFrame.decode(frame,frame.length);
        if(p.fields.get("draftRoute")!=null)slot=slot.substring(0,slot.length()-1)+",\"draftRoute\":"+p.fields.get("draftRoute")+"}";
        s+="\t"+slot;
        System.out.println(s);System.out.flush();
    """)
    rep(p+'ModelLink','times=timing;stop(report,n);',r"""
        times=timing;stop(report,n);
        String perf=java.util.Arrays.toString(new long[]{elapsed,requests,scans,timing[2],timing[3],timing[4]});
        String payload="{\"kind\":\"stop\",\"report\":\""+report+"\",\"count\":"+n+
            ",\"phases\":"+java.util.Arrays.toString(timing)+",\"perf\":"+perf+"}";
        byte[] frame=signals.frame(payload);
        System.out.println("END\t"+LinkFrame.decode(frame,frame.length));System.out.flush();
    """)
runner="TestDraftJourney" if draft else "TestDetour" if detour else "TestLiveJourney" if journey else "TestLiveRunner"
if long_route:runner='TestItinerary'
if field:
    runner='TestField'
    from check_live_panel import stubs as panel
    stubs.update(panel)
    add('android.text.InputType','public static final int TYPE_TEXT_FLAG_NO_SUGGESTIONS=524288;')
    rep(c,'class Helper{','class Helper extends Companion{Helper(){super(Controls.this);}')
    rep(c,'void layout(int m){mode=m;}','void layout(int m){mode=m;helper.ui.clear();}')
    add(c,"""
        static final int CARD=7,PICK_APPS=13,MINT=1,VERIFY=6;
        android.widget.EditText input;
        void preparing(String label){layout(VERIFY);}
        void armDirect(String label,Runnable cb){throw new AssertionError("Skipped explicit draft scope");}
        <T>T getSystemService(Class<T> type){return null;}
    """)
    add(p+'ModelLink',"""
        static boolean canAdvise(){return true;}
        static void stop(){}
        interface Callback {void done(LinkFrame.Result result,String error);}
        static void advise(String goal,Callback cb){throw new AssertionError("Unnecessary planner");}
        static void advise(String goal,boolean web,Callback cb){throw new AssertionError("Unnecessary web planner");}
    """)
    add(p+'PhoneApps',"""
        static java.util.List<Phone.Entry> local;
        static java.util.concurrent.Future<?> available(Controls c,String pkg,java.util.function.Consumer<java.util.List<Phone.Entry>> cb){
            cb.accept(local);return null;
        }
        static java.util.concurrent.Future<?> all(Controls c,java.util.function.Consumer<java.util.List<Phone.Entry>> cb){
            return available(c,null,cb);
        }
    """)
    rep(p+'ModelLink','System.out.println(s);System.out.flush();',r'System.out.println(s+"\t"+TestField.state);System.out.flush();')
    rep(p+'ModelLink','o.fields.get("type")+":"+o.fields.get("label")',
        '(Boolean.TRUE.equals(o.fields.get("multiline"))?"write-lines":o.fields.get("type"))+":"+o.fields.get("label")')
if '--keys' in sys.argv:
    runner='TestKeyPointer'
    from key_stubs import setup
    setup(stubs,add,rep,c,p)
with tempfile.TemporaryDirectory() as h:
    paths=[]
    for name,source in stubs.items():
        path=Path(h)/(name.split('.')[-1]+'.java')
        path.write_text('package '+name.rsplit('.',1)[0]+';\n'+source+'\n');paths.append(str(path))
    screen=Path(h)/'LiveScreen.java'
    screen.write_text((src/'LiveScreen.java').read_text().replace('Executors.newSingleThreadExecutor()','new Immediate()'))
    cp=str(src/'classes')
    if not field and not journey and runner=='TestLiveRunner':cp+=':'+str(src/'android.jar')
    if field:
        cp+=':'+str(src/'android.jar')
        paths.extend([str(src/'LivePanel.java'),str(src/'tests/PanelUi.java')])
    if runner=='TestKeyPointer':paths.append(str(src/'KeyPointer.java'))
    sp.run(['javac','-cp',cp,'-sourcepath',h,'-d',h,*paths,str(screen),str(src/'ScreenReadout.java'),str(src/'PageSeek.java'),str(src/'ReflexPath.java'),str(src/'PhoneUI.java'),str(src/'EditorTarget.java'),str(src/'ScrollPath.java'),str(src/'LiveAgent.java'),str(src/'ReceiptClock.java'),str(src/'tests'/(runner+'.java'))],check=True)
    args=['java','-cp',h+':'+cp,'nl.lokaal.aiknop.'+runner]
    if long_route:
        from check_itinerary import run
        run(args)
        run(args+['scroll'],scroll=True)
    elif field:
        from check_field import run
        run(args+(['short'] if '--short' in sys.argv else ['scoped'] if '--scoped' in sys.argv else []),'--model' in sys.argv)
    elif journey:
        from journey import run
        if detour:
            for v in ([0,5] if '--real' in sys.argv else range(6)):run(args+[str(v)])
        else:run(args)
    elif '--interruptions' in sys.argv:sp.run(args+['interruptions'],check=True,timeout=100)
    elif '--permutations' in sys.argv:sp.run(args+['permutations'],check=True,timeout=50)
    else:sp.run(args,check=True,timeout=12)
