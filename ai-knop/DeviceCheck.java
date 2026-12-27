package nl.lokaal.aiknop;

import android.app.Dialog;
import android.content.Intent;
import android.content.pm.ProviderInfo;
import android.graphics.Color;
import android.net.Uri;
import android.os.*;
import android.provider.DocumentsContract;
import android.system.*;
import android.view.*;
import android.view.accessibility.*;
import android.webkit.*;
import android.widget.*;
import java.nio.charset.StandardCharsets;
import java.util.*;
import java.util.regex.*;

/**
 * A short foreground hardware check. Only a fresh, writable Termux test
 * document can request it. Neither intents nor the model supply an action,
 * a web address, a selector, a label, a path to export or a command.
 * Input testing also opens the official AutoInput editor for one synthetic
 * click. All measured clicks target our own dialog. Separately observe the package
 * of two expected window events for at most 12 s. No text leaves the app.
 */
final class DeviceCheck {
    static final String ACTION="nl.lokaal.aiknop.MEET";
    private static final String AUTH="com.termux.documents";
    private static final Pattern PATH=Pattern.compile("/data/data/com[.]termux/files/home/AI-werk/proeven/([a-f0-9]{24})[.]test");
    private static DeviceCheck active;
    private static int epoch;
    private static final Handler ui=new Handler(Looper.getMainLooper());
    private static boolean idle(){
        Controls c=Controls.instance;
        return ModelLink.live()&&c!=null&&c.stopReady()&&!c.live.active()&&
            (c.mode==Controls.IDLE||c.mode==Controls.WRITE);
    }
    static void start(Main owner,Intent i){
        if(!ACTION.equals(i.getAction())||active!=null)return;
        // A detached exercise has no access to the display or accessibility.
        // Never allow its entry flag to start any of the on-screen trials.
        final boolean exercise=i.getBooleanExtra("eigenproef",false);
        if(exercise?!exerciseReady():!idle())return;
        Uri u=i.getData();
        int flags=Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_WRITE_URI_PERMISSION;
        if(u==null||!"content".equals(u.getScheme())||!AUTH.equals(u.getAuthority())||
            (i.getFlags()&flags)!=flags)return;
        final int request=++epoch;
        long before=SystemClock.elapsedRealtime();
        new Thread(()->{
            ParcelFileDescriptor fd=null;
            try{
                ProviderInfo provider=owner.getPackageManager().resolveContentProvider(AUTH,0);
                String path=DocumentsContract.getDocumentId(u);
                Matcher m=PATH.matcher(path);
                if(provider==null||!"com.termux".equals(provider.packageName)||!m.matches()||
                    !DocumentsContract.buildDocumentUri(AUTH,path).equals(u))return;
                fd=owner.getContentResolver().openFileDescriptor(u,"rw");
                byte[] expected=("AICHECK1 "+m.group(1)+"\n").getBytes(StandardCharsets.US_ASCII);
                byte[] read=new byte[expected.length];
                if(fd==null||fd.getStatSize()!=read.length||!OsConstants.S_ISREG(Os.fstat(fd.getFileDescriptor()).st_mode)||
                   Os.pread(fd.getFileDescriptor(),read,0,read.length,0)!=read.length)return;
                if(exercise!=(read[7]=='T'||read[7]=='U'||read[7]=='V'))return;
                boolean series=read[7]=='C',profile=read[7]=='H';
                boolean input=read[7]=='I'||read[7]=='J';
                boolean menus=read[7]>='M'&&read[7]<='V';
                int mode=menus?18+read[7]-'M':read[7]=='L'?17:read[7]=='K'?16:input?(read[7]=='I'?14:15):read[7]=='G'?13:read[7]=='F'?12:read[7]=='E'?11:read[7]=='D'?10:(series||profile)?4:read[7]-'0';
                if(mode<1||mode>9&&!input&&!menus&&read[7]!='L'&&read[7]!='K'&&read[7]!='D'&&read[7]!='E'&&read[7]!='F'&&read[7]!='G')return;
                if(mode!=1)expected[7]=read[7];
                if(!Arrays.equals(expected,read))return;
                DeviceCheck check=new DeviceCheck(owner,fd,read.length,before);
                check.mode=mode;check.speed=mode!=1;check.series=series;check.profile=profile;
                fd=null;
                ui.post(()->{
                    if(request!=epoch)check.close("stop");
                    else if(exercise)check.exercise();
                    else check.open(0);
                });
            }catch(Exception ignored){}
            finally{try{if(fd!=null)fd.close();}catch(Exception ignored){}}
        },"AI-knop-meting").start();
    }
    static void stop(){epoch++;if(active!=null)active.close("stop");}
    static void event(AccessibilityEvent e){
        DeviceCheck a=active;
        if(a==null)return;
        if(a.reader!=null){a.reader.event(e);return;}
        if(a.blind!=null){a.blind.event(e);return;}
        if(a.sprint!=null){a.sprint.event(e);return;}
        if(a.phase<4||e.getEventType()!=AccessibilityEvent.TYPE_WINDOW_STATE_CHANGED)return;
        if(SystemClock.elapsedRealtime()>a.end||!idle()){a.close("expired");return;}
        CharSequence p=e.getPackageName();
        if(p==null)return;
        if(a.phase==4&&"com.android.settings".contentEquals(p)){
            a.phase=5;a.record("settings");
        }else if(a.phase==5&&"com.termux".contentEquals(p)){
            a.phase=6;a.close("terminal");
        }
    }
    private final Main owner;
    private final long begin;
    private final ParcelFileDescriptor file;
    private int pos,phase,polls;
    private boolean linkSent,pageText;
    private long shown;
    private long end;
    private final String tag="Proef "+UUID.randomUUID().toString().substring(0,6);
    private final String one="Kies Linde",two="Linde 16 euro";
    private Dialog panel;
    private WebView web;
    private TextView title;
    private DeviceCheck(Main m,ParcelFileDescriptor f,int n,long b){
        owner=m;file=f;pos=n;begin=b;
    }
    private boolean record(String kind){
        try{
            byte[] out=(kind+" "+(SystemClock.elapsedRealtime()-begin)+" "+polls+"\n").getBytes(StandardCharsets.US_ASCII);
            if(file.getStatSize()!=pos||pos+out.length>(series?50176:speed?17408:1024)||Os.pwrite(file.getFileDescriptor(),out,0,out.length,pos)!=out.length)return false;
            pos+=out.length;return true;
        }catch(Exception e){return false;}
    }
    private boolean speed,series;
    private int mode;
    // Off the timing path: one sample before and one after a specifically
    // requested synthetic menu benchmark. No sampling in live use.
    private boolean profile;
    private String beforeProfile;
    private String profileRow(){
        long pss=-1,charge=-1,thermal=-1,charging=-1;
        try{
            BatteryManager b=owner.getSystemService(BatteryManager.class);
            if(b!=null){
                charging=b.isCharging()?1:0;
                int value=b.getIntProperty(BatteryManager.BATTERY_PROPERTY_CHARGE_COUNTER);
                if(value>0&&value<=100000000)charge=value;
            }
        }catch(RuntimeException ignored){}
        if(Build.VERSION.SDK_INT>=29)try{
            PowerManager power=owner.getSystemService(PowerManager.class);
            if(power!=null){
                int value=power.getCurrentThermalStatus();
                if(value>=0&&value<=6)thermal=value;
            }
        }catch(RuntimeException ignored){}
        try{pss=android.os.Debug.getPss();}catch(RuntimeException ignored){}
        return "profile "+(SystemClock.elapsedRealtime()-begin)+" "+android.os.Process.getElapsedCpuTime()+
               " "+pss+" "+charge+" "+charging+" "+thermal+"\n";
    }
    private InputTrial input;
    static void ownerGone(Main owner){
        if(active!=null&&(active.input!=null||active.menu!=null||active.editor!=null||active.board!=null)&&active.owner==owner)active.close("stop");
    }
    static void editorResult(Main owner,int result,Intent data){
        if(active!=null&&active.input!=null&&active.owner==owner)active.input.result(result,data);
    }
    boolean measure(String key,long... values){
        if(active!=this||phase<0||input==null||values.length>8||!key.matches("editor|helper|filled|manual|format|configured|tap|miss"))return false;
        StringBuilder s=new StringBuilder(key);
        for(long n:values){
            if(n<0||n>60000000000L)return false;
            s.append(' ').append(n);
        }
        byte[] line=s.append('\n').toString().getBytes(StandardCharsets.US_ASCII);
        try{
            if(pos+line.length>15700||file.getStatSize()!=pos||
                Os.pwrite(file.getFileDescriptor(),line,0,line.length,pos)!=line.length)return false;
            pos+=line.length;return true;
        }catch(Exception e){return false;}
    }
    private PhoneSprint sprint;
    private ScreenTrial blind;
    private PageTrial reader;
    private MenuTrial menu;
    interface Exercise {void start();void close();}
    private Exercise board;
    private static boolean exerciseReady(){
        return ModelLink.testActive()&&ModelLink.trialReady()&&!Controls.busy();
    }
    private void exercise(){
        if((mode<25||mode>27)||active!=null||!exerciseReady()||owner.isFinishing()||owner.isDestroyed()||
           SystemClock.elapsedRealtime()-begin>4000){close("busy");return;}
        active=this;
        if(!record("active")){close("io");return;}
        try{
            board=mode==27?new DraftTrial(owner,this):mode==26?new WidgetTrial(owner,this):new ReadingTrial(owner,this);
            board.start();
        }catch(Exception e){close("unavailable");}
    }
    boolean exerciseLine(String label,long... fields){
        if(active!=this||board==null||phase<0||!label.matches(mode==27?"draft|entry|do|readback":mode==26?"route|press|finish":"task|layout|row|turn|moved|score")||fields.length>14)return false;
        StringBuilder text=new StringBuilder(label);
        for(long n:fields){
            if(n<0||n>99999999)return false;
            text.append(' ').append(n);
        }
        return record(text.toString());
    }
    boolean exercising(){return active==this&&phase>=0&&board!=null;}
    void menuResult(int stage,int presses,int proposals,int verified,int fromModel,long elapsed,long waiting){
        if(!sprinting()||menu==null||stage<0||stage>20||presses<0||presses>3||
           proposals<0||proposals>3||verified<0||verified>proposals||fromModel<0||fromModel>4||
           elapsed<0||elapsed>65000||waiting<0||waiting>elapsed){close("stop");return;}
        if(!record("menu "+stage+" "+presses+" "+proposals+" "+verified+" "+fromModel+" "+elapsed+" "+waiting)){
            close("io");return;
        }
        close(stage==0?"verified":"failed");
    }
    // The test app can report only bounded integers about these generated
    // pages. Neither user input nor the answer itself appears in the log.
    void readingScores(long[][] rows,int n,int code,int verified,int steps,int decisions,long ms){
        if(!sprinting()||reader==null||reader.size()!=n||n<0||n>25){close("stop");return;}
        try{
            StringBuilder buffer=new StringBuilder();
            for(int i=0;i<n;i++){
                if(rows[i].length!=10){close("io");return;}
                buffer.append("view");
                for(long value:rows[i]){
                    if(value<0||value>1000000){close("io");return;}
                    buffer.append(' ').append(value);
                }
                buffer.append('\n');
            }
            if(mode==17&&code==0){
                long checked=reader.guardMillis();
                if(checked<=0||checked>2600){close("stop");return;}
                buffer.append("guard ").append(checked).append('\n');
            }
            buffer.append("grade ").append(code).append(' ').append(verified).append(' ').append(steps)
                  .append(' ').append(decisions).append(' ').append(ms).append('\n');
            byte[] data=buffer.toString().getBytes(StandardCharsets.US_ASCII);
            if(data.length>4096||file.getStatSize()!=pos||
                Os.pwrite(file.getFileDescriptor(),data,0,data.length,pos)!=data.length){close("io");return;}
            pos+=data.length;close("measured");
        }catch(Exception e){close("io");}
    }
    void blindScores(long[][] rows){
        if(!sprinting()||blind==null||rows.length!=(mode==13?ScreenTrial.LINKS:ScreenTrial.COUNT)||blind.seen()!=rows.length){close("stop");return;}
        try{
            StringBuilder buffer=new StringBuilder();
            for(long[] row:rows){
                if(row.length!=ScreenTrial.WIDTH){close("io");return;}
                buffer.append("trial");
                for(long value:row){
                    if(value<0||value>1000000){close("io");return;}
                    buffer.append(' ').append(value);
                }
                buffer.append('\n');
            }
            byte[] data=buffer.toString().getBytes(StandardCharsets.US_ASCII);
            if(data.length>16384||file.getStatSize()!=pos||
                Os.pwrite(file.getFileDescriptor(),data,0,data.length,pos)!=data.length){close("io");return;}
            pos+=data.length;close("measured");
        }catch(Exception e){close("io");}
    }
    boolean comparing(){return series;}
    boolean sprinting(){return speed&&active==this&&phase>=0&&idle();}
    void scores(long[][] rows){
        if(!sprinting()||sprint==null||rows.length!=sprint.count){close("stop");return;}
        try{
            StringBuilder buffer=new StringBuilder();
            if(profile)buffer.append(beforeProfile).append(profileRow());
            for(long[] row:rows){
                if(row.length!=(mode<4?9:13)){close("io");return;}
                buffer.append("sample");
                for(long value:row)buffer.append(' ').append(value);
                buffer.append('\n');
            }
            byte[] data=buffer.toString().getBytes(StandardCharsets.US_ASCII);
            if(data.length>16384||file.getStatSize()!=pos||
                Os.pwrite(file.getFileDescriptor(),data,0,data.length,pos)!=data.length){close("io");return;}
            pos+=data.length;polls=rows.length;
            if(series&&mode<6){
                if(!record("section")){close("io");return;}
                sprint.close();sprint=null;mode++;
                ui.postDelayed(()->nextPart(0),100);
            }else close("verified");
        }catch(Exception e){close("io");}
    }
    private void nextPart(int attempts){
        if(!sprinting()||!series||sprint!=null||owner.isFinishing()||owner.isDestroyed()){
            if(active==this)close("stop");
            return;
        }
        if(!owner.hasWindowFocus()){
            if(attempts>=6)close("hidden");
            else ui.postDelayed(()->nextPart(attempts+1),50);
            return;
        }
        try{sprint=new PhoneSprint(owner,this,mode);sprint.open();}
        catch(RuntimeException e){close("unavailable");}
    }
    void close(String result){
        if(active==this)active=null;
        if(phase<0)return;
        phase=-1;
        boolean keepEditor=editor!=null&&ownsEditor()&&!emptyEditor();
        if(editor!=null){
            boolean empty=emptyEditor();editor=null;
            if(empty)bar.cancel(null);
            bar=null;
        }
        if(board!=null){board.close();board=null;}
        if(menu!=null){menu.close();menu=null;}
        if(input!=null){polls=input.seen();input.close();input=null;}
        if(reader!=null){polls=reader.size();reader.close();reader=null;}
        if(blind!=null){polls=blind.seen();blind.close();blind=null;}
        if(sprint!=null){polls=sprint.seen();sprint.close();sprint=null;}
        record(result);
        try{file.close();}catch(Exception ignored){}
        dismiss();
        // This profile owns a fresh foreground activity opened by MEET.
        // Leave the user where they were once it ends or is stopped.
        if(!keepEditor&&mode>=4&&ACTION.equals(owner.getIntent().getAction())&&!owner.isFinishing()&&!owner.isDestroyed())owner.finish();
    }
    private void dismiss(){
        if(panel!=null){try{panel.dismiss();}catch(Exception ignored){}panel=null;}
        if(web!=null){try{web.stopLoading();web.destroy();}catch(Exception ignored){}web=null;}
    }
    // Authenticated foreground measurement of our own empty composer only.
    // No injected input, speech, model prompt, screenshots or app content.
    private Controls bar;
    private EditText editor;
    private boolean ownsEditor(){
        return bar!=null&&bar==Controls.instance&&!bar.closing&&bar.mode==Controls.WRITE&&
            editor!=null&&bar.input==editor;
    }
    private boolean emptyEditor(){
        return ownsEditor()&&editor.length()==0&&bar.reply==null&&!bar.helper.dictating();
    }
    private void openEditor(){
        bar=Controls.instance;
        if(bar==null||!ModelLink.trialReady()||Controls.busy()||!bar.draft.isEmpty()||!bar.stopReady()||
            owner!=Main.active||!owner.hasWindowFocus()||
            bar.window(true,owner.getPackageName(),true)==null){close("busy");return;}
        bar.write();editor=bar.input;
        if(!emptyEditor()){close("unavailable");return;}
        ui.postDelayed(()->measureEditor(0),1000);
    }
    private void measureEditor(int attempt){
        if(active!=this||phase<0)return;
        if(!emptyEditor()||!sprinting()||owner.isDestroyed()||owner.isFinishing()){
            close("stop");return;
        }
        try{
            KeyboardDock dock=bar.dock;
            if(!dock.joined||dock.ime<=0||!editor.isShown()||!editor.hasFocus()){
                if(attempt<4)ui.postDelayed(()->measureEditor(attempt+1),250);
                else close("keyboard");
                return;
            }
            int[] xy=new int[2];bar.header.getLocationOnScreen(xy);
            int gap=dock.keyboardTop-xy[1]-bar.header.getHeight();
            int unit=Math.max(1,bar.dp(1));
            boolean controls=bar.stopReady()&&bar.mic.isShown()&&bar.mic.isEnabled()&&
                bar.mic.isClickable()&&bar.mic.getWidth()>=bar.dp(44)&&editor.getWidth()>=bar.dp(80)&&
                bar.first.isShown()&&bar.first.isEnabled()&&bar.stop.isEnabled()&&
                bar.stop.getWidth()>=bar.dp(46)&&bar.stop.getHeight()>=bar.dp(42);
            if(!record("dock "+gap+" "+unit+" "+(controls?1:0)+" "+(bar.edge.showing()?1:0))){
                close("io");return;
            }
            close(controls&&Math.abs(gap)<=unit?"verified":"offset");
        }catch(RuntimeException failure){close("unavailable");}
    }
    private void checkEditor(){
        // Detached, synthetic editor, same settings as the text bar.
        // No real clipboard access, keyboard, screen capture or model call.
        EditText field=new EditText(owner);
        field.setSingleLine(true);
        field.setInputType(android.text.InputType.TYPE_CLASS_TEXT|android.text.InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        TextActions.prepare(field);
        char[] chars=new char[Brief.MAX];Arrays.fill(chars,'x');
        String content=new String(chars,0,chars.length-6)+" EINDE";
        field.getText().replace(0,field.length(),content);
        boolean intact=content.contentEquals(field.getText());
        field.getText().append('!');
        record(intact&&field.length()==Brief.MAX+1?"editor_full":"editor_short");
    }
    private void open(int attempt){
        if(attempt==0){
            if(active!=null){close("busy");return;}
            active=this;
        }
        if(active!=this)return;
        if(!idle()||owner.isFinishing()||owner.isDestroyed()||SystemClock.elapsedRealtime()-begin>4000){close("busy");return;}
        if(!owner.hasWindowFocus()){
            if(attempt>=36){close("hidden");return;}
            ui.postDelayed(()->open(attempt+1),65);return;
        }
        if(!record("active")){close("io");return;}
        try{
            if(mode==23){openEditor();return;}
            if(mode>=18&&mode<=22){menu=new MenuTrial(owner,this,mode);menu.open();return;}
            if(mode==14||mode==15){input=new InputTrial(owner,this,mode==15);input.open();return;}
            if(profile)beforeProfile=profileRow();
            if(mode==11||mode==12||mode==16||mode==17){
                reader=new PageTrial(owner,this,mode==12,mode==16||mode==17,mode==17);
                reader.open();return;
            }
            if(mode==10||mode==13){blind=new ScreenTrial(owner,this,mode==13);blind.open();return;}
            if(speed){sprint=new PhoneSprint(owner,this,mode);sprint.open();return;}
            checkEditor();
            panel=new Dialog(owner);
            panel.requestWindowFeature(Window.FEATURE_NO_TITLE);
            panel.setOnCancelListener(x->{if(active==this)close("stop");});
            panel.setCanceledOnTouchOutside(false);
            LinearLayout body=new LinearLayout(owner);
            body.setOrientation(LinearLayout.VERTICAL);
            body.setBackgroundColor(Main.NAVY);
            int pad=Math.round(16*owner.getResources().getDisplayMetrics().density);
            body.setPadding(pad,pad,pad,pad);
            title=new TextView(owner);title.setTextColor(Main.MINT);title.setTextSize(20);
            title.setText("Lokale schermtest");
            body.addView(title);
            TextView desc=new TextView(owner);desc.setTextColor(Color.WHITE);desc.setTextSize(16);
            desc.setText("Ik controleer alleen dit proefvenster. De testpagina blijft offline.");
            body.addView(desc);
            Button button=new Button(owner);button.setAllCaps(false);button.setText(tag);
            button.setOnClickListener(v->{
                if(active!=this||phase!=1)return;
                phase=2;record("native");title.setText("Webpagina controleren");
                button.setEnabled(false);web.setVisibility(View.VISIBLE);
                page("<a style='display:flex;align-items:center;justify-content:center;height:100vh;width:100vw' href='proef://linde'>"+one+"</a>");
            });
            body.addView(button);
            web=new WebView(owner);
            WebSettings prefs=web.getSettings();
            prefs.setJavaScriptEnabled(false);prefs.setAllowContentAccess(false);prefs.setAllowFileAccess(false);
            prefs.setBlockNetworkLoads(true);prefs.setBlockNetworkImage(true);prefs.setSaveFormData(false);
            // WebView implementations do not all index virtual children for
            // findAccessibilityNodeInfosByText. Count actual matches inside
            // this isolated page and verify the destination independently.
            web.setFindListener((ordinal,count,done)->{
                if(active!=this||!done||count!=1)return;
                if(phase==2&&!pageText){pageText=true;record("web_text");}
                else if(phase==3&&two.equals(web.getTitle())){
                    record("result_text");
                    ui.post(()->{if(active==this&&phase==3&&idle())ready("verified");});
                }
            });
            web.setWebViewClient(new WebViewClient(){
                @Override public void onPageFinished(WebView w,String url){
                    if(active!=DeviceCheck.this||w!=web||phase<2||phase>3)return;
                    String wanted=phase==2?one:two;
                    if(!wanted.equals(w.getTitle()))return;
                    shown=SystemClock.elapsedRealtime();
                    record(phase==2?"web_loaded":"result_loaded");
                    w.findAllAsync(wanted);
                }
                @Override public boolean shouldOverrideUrlLoading(WebView w,WebResourceRequest request){
                    if(active==DeviceCheck.this&&phase==2&&request.isForMainFrame()&&"proef://linde".equals(request.getUrl().toString())){
                        phase=3;record("link");page("<h2>"+two+"</h2>");
                    }
                    return true;
                }
            });
            web.setVisibility(View.GONE);
            body.addView(web,new LinearLayout.LayoutParams(-1,11*pad));
            Button stop=new Button(owner);stop.setText("STOP");stop.setTextColor(Color.WHITE);stop.setBackgroundColor(0xff982648);
            stop.setOnClickListener(v->stop());body.addView(stop);
            panel.setContentView(body);panel.show();
            Window window=panel.getWindow();
            if(window!=null)window.setLayout(-1,-2);
            end=SystemClock.elapsedRealtime()+9000;
            ui.postDelayed(this::read,120);
        }catch(RuntimeException e){close("unavailable");}
    }
    private void page(String content){
        String html="<html><head><meta name='viewport' content='width=device-width'><title>"+
            (phase==2?one:two)+"</title></head><body style='margin:0;font:20px sans-serif'>"+content+"</body></html>";
        web.loadDataWithBaseURL(null,html,"text/html","UTF-8",null);
    }
    private void read(){
        if(active!=this||phase<0||phase>=4)return;
        if(!idle()||panel==null||!panel.isShowing()||owner.isFinishing()||owner.isDestroyed()){close("cancel");return;}
        if(SystemClock.elapsedRealtime()>end){
            if(phase>=2)ready("web_timeout");else close("timeout");return;
        }
        if(!panel.getWindow().getDecorView().hasWindowFocus()){
            if(polls>0){close("hidden");return;}
        }else try{
            // The one synthetic link fills this local WebView. Use a single
            // view-local gesture only after a unique text match, never a
            // screen-coordinate tap. A missing result never causes a replay.
            if(phase==2&&pageText&&!linkSent&&shown>0&&SystemClock.elapsedRealtime()-shown>380&&
               web.isShown()&&web.getWidth()>1&&web.getHeight()>1&&one.equals(web.getTitle())){
                linkSent=true;
                web.clearMatches();
                long at=SystemClock.uptimeMillis();
                float x=web.getWidth()/2f,y=web.getHeight()/2f;
                record("local_touch");
                for(int act:new int[]{MotionEvent.ACTION_DOWN,MotionEvent.ACTION_UP}){
                    MotionEvent event=MotionEvent.obtain(at,at,act,x,y,0);
                    web.dispatchTouchEvent(event);event.recycle();
                }
            }
            AccessibilityNodeInfo root=Controls.instance.getRootInActiveWindow();
            String pkg=owner.getPackageName();
            polls++;
            if(root!=null&&pkg.equals(root.getPackageName())&&root.isVisibleToUser()){
                String target=phase<2?tag:phase==2?one:two;
                List<AccessibilityNodeInfo> nodes=root.findAccessibilityNodeInfosByText(target);
                for(AccessibilityNodeInfo n:nodes){
                    if(!n.isVisibleToUser()||!pkg.equals(n.getPackageName())||n.getWindowId()!=root.getWindowId()||
                       n.isPassword()||n.isEditable()||!target.equals(String.valueOf(n.getText()).trim()))continue;
                    if(phase==3){ready("verified");return;}
                    if(phase==1||phase==2&&linkSent||!n.isClickable()||!n.isEnabled()||!n.refresh())continue;
                    if(phase==0){phase=1;record("label");}
                    if(phase==2)linkSent=true;
                    if(!n.performAction(AccessibilityNodeInfo.ACTION_CLICK)){close("declined");return;}
                    if(target.equals(one))record("clicked");
                    break;
                }
            }
        }catch(RuntimeException e){close("read_error");return;}
        ui.postDelayed(this::read,96);
    }
    private void ready(String status){
        if(active!=this||phase>=4)return;
        record(status);phase=4;
        end=SystemClock.elapsedRealtime()+12000;
        dismiss();
        record("ready");
        ui.postDelayed(()->{if(active==this)close("expired");},12000);
    }
}

