package nl.lokaal.aiknop;

import android.accessibilityservice.AccessibilityServiceInfo;
import android.app.*;
import android.content.*;
import android.content.pm.*;
import android.graphics.*;
import android.os.*;
import android.view.*;
import android.view.accessibility.*;
import android.webkit.*;
import android.widget.*;
import java.util.concurrent.Future;
import java.security.SecureRandom;

/** Short-lived experiment, never a backend for live commands. Only AutoInput's
 * explicit Locale editor can return settings. No model, clipboard, network or
 * arbitrary target. The click label is fresh and exists only in this dialog.
 * One in-flight click, with both a frame commit and a fresh UI check required. */
final class InputTrial {
    static final int REQUEST=7195;
    static final String PKG="com.joaomgcd.autoinput";
    private static final String PREFIX="com.twofortyfouram.locale.intent.";
    private static final String BUNDLE=PREFIX+"extra.BUNDLE", BLURB=PREFIX+"extra.BLURB";
    private static final String RECEIVER=PKG+".broadcastreceiver.BroadcastReceiverFire";
    private static final String WEB="https://invoer.invalid/";
    private final DeviceCheck host;
    private final Main owner;
    private final Controls c=Controls.instance;
    private final Handler ui=new Handler(Looper.getMainLooper());
    private final InputPair pair=new InputPair();
    private final Phone.Entry[] apps;
    private final boolean classic;
    private final int nonce=new SecureRandom().nextInt(1<<24);
    private final String label=InputPair.label(nonce),editor;
    private InputEditor assistant;
    private final String goal="Tik op ‘"+label+"’.";
    private Live.Run run;
    private Dialog panel;
    private LinearLayout body;
    private TextView status;
    private Button button;
    private WebView web;
    private Future<?> pending;
    private Bundle config;
    private boolean closed,editing,onSite,webReady,armed;
    private int window=-1,heard=-1,lastCode;
    InputTrial(Main m,DeviceCheck h,boolean one){
        owner=m;host=h;classic=one;
        editor=PKG+".activity.ActivityConfig"+(classic?"PerformAction":"Actionv2");
        apps=new Phone.Entry[]{new Phone.Entry("Proef","Proef",owner.getPackageName(),".Main")};
    }
    private int dp(int p){return owner.dp(p);}
    private static long now(){return SystemClock.elapsedRealtimeNanos();}
    private boolean ready(){
        return !closed&&host.sprinting()&&c==Controls.instance&&c.mode==Controls.IDLE&&
            !owner.isFinishing()&&!owner.isDestroyed()&&c.stopReady()&&c.unlocked();
    }
    private boolean focus(){
        return ready()&&panel!=null&&panel.isShowing()&&panel.getWindow().getDecorView().hasWindowFocus();
    }
    private boolean supported(){
        try{
            PackageManager pm=owner.getPackageManager();
            ApplicationInfo a=pm.getApplicationInfo(PKG,0);
            if(!a.enabled||!"com.android.vending".equals(pm.getInstallSourceInfo(PKG).getInstallingPackageName()))return false;
            ActivityInfo e=pm.getActivityInfo(new ComponentName(PKG,editor),0);
            ActivityInfo r=pm.getReceiverInfo(new ComponentName(PKG,RECEIVER),0);
            if(!e.exported||!r.exported||!e.enabled||!r.enabled)return false;
            AccessibilityManager manager=owner.getSystemService(AccessibilityManager.class);
            for(AccessibilityServiceInfo info:manager.getEnabledAccessibilityServiceList(AccessibilityServiceInfo.FEEDBACK_ALL_MASK)){
                ResolveInfo item=info.getResolveInfo();
                if(item!=null&&item.serviceInfo!=null&&PKG.equals(item.serviceInfo.packageName))return true;
            }
        }catch(Exception ignored){}
        return false;
    }
    void open(){
        if(!ready()){host.close("busy");return;}
        if(!supported()){host.close("inactive");return;}
        if(!host.measure("editor",classic?1:0,nonce)){host.close("io");return;}
        editing=true;
        Intent edit=new Intent(PREFIX+"action.EDIT_SETTING").setClassName(PKG,editor)
            .putExtra(PREFIX+"extra.BREADCRUMB","AI-knop  ·  snelheidsproef");
        try{
            owner.startActivityForResult(edit,REQUEST);
            if(!classic){
                assistant=new InputEditor(c,host,InputPair.command(nonce),()->editing&&ready());
                assistant.start();
            }
            ui.postDelayed(()->{if(editing)host.close("editor_timeout");},180000);
        }catch(ActivityNotFoundException|SecurityException ex){host.close("editor_blocked");}
    }
    void result(int result,Intent data){
        if(!editing||closed)return;
        editing=false;
        if(assistant!=null)assistant.close();
        if(result!=Activity.RESULT_OK||data==null){host.close("cancel");return;}
        if(!ready()){host.close("stop");return;}
        try{
            String text=data.getStringExtra(BLURB);
            Bundle value=data.getBundleExtra(BUNDLE);
            if(!InputPair.accepts(text,nonce,classic)){
                // No text from the external editor or its configuration leaves Android.
                if(text!=null)host.measure("format",text.length(),text.contains(label)?1:0,
                    text.contains(InputPair.command(nonce))?1:0,text.split("\n").length);
                host.close("unmatched");return;
            }
            if(value==null||value.isEmpty()||value.hasFileDescriptors()||!simple(value,0)){
                host.close("bad_bundle");return;
            }
            Parcel p=Parcel.obtain();
            try{
                p.writeBundle(value);
                if(p.dataSize()>25000){host.close("oversize");return;}
            }finally{p.recycle();}
            config=value;
            host.measure("configured",classic?1:0);
            later(150,()->present(0));
        }catch(RuntimeException ex){host.close("bad_bundle");}
    }
    private boolean simple(Bundle b,int depth){
        if(depth>4||b.size()>96)return false;
        for(String k:b.keySet()){
            Object a=b.get(k);
            if(a==null||a instanceof String||a instanceof Boolean||a instanceof Integer||
               a instanceof Float||a instanceof Long||a instanceof Double||a instanceof String[]||
               a instanceof int[]||a instanceof boolean[]||a instanceof byte[])continue;
            if(a instanceof Bundle&&simple((Bundle)a,depth+1))continue;
            return false;
        }
        return true;
    }
    private void later(long ms,Runnable task){
        ui.postDelayed(()->{
            if(closed)return;
            if(!ready()){host.close("stop");return;}
            try{task.run();}catch(RuntimeException ex){host.close("invalid");}
        },ms);
    }
    private void present(int retries){
        if(!owner.hasWindowFocus()){
            if(retries>=40){host.close("hidden");return;}
            later(60,()->present(retries+1));return;
        }
        if(!supported()){host.close("inactive");return;}
        panel=new Dialog(owner);
        panel.requestWindowFeature(Window.FEATURE_NO_TITLE);
        panel.setOnCancelListener(v->host.close("stop"));
        panel.setCanceledOnTouchOutside(false);
        body=new LinearLayout(owner);
        body.setOrientation(LinearLayout.VERTICAL);
        body.setPadding(dp(20),dp(20),dp(20),dp(20));body.setBackgroundColor(Main.NAVY);
        TextView header=new TextView(owner);header.setText("AI-knop  ×  AutoInput");
        header.setTextColor(Main.MINT);header.setTextSize(20);body.addView(header);
        status=new TextView(owner);status.setTextSize(15);status.setTextColor(Color.WHITE);
        status.setText("De proef bedient alleen de testknop.");body.addView(status,-1,dp(54));
        button=new Button(owner);button.setAllCaps(false);button.setText(label);
        button.setOnClickListener(v->effect(false));body.addView(button,-1,dp(80));
        Button stop=new Button(owner);stop.setText("STOP");stop.setTextColor(Color.WHITE);
        stop.setBackgroundColor(0xff982648);stop.setOnClickListener(v->host.close("stop"));
        body.addView(stop,-1,dp(54));panel.setContentView(body);panel.show();
        panel.getWindow().setLayout(-1,-2);panel.getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        panel.getWindow().getDecorView().getViewTreeObserver().addOnWindowFocusChangeListener(
            yes->{if(!closed&&!yes)host.close("hidden");});
        later(80000,()->host.close("timeout"));
        later(230,this::prepare);
    }
    private void prepare(){
        if(!focus()){host.close("hidden");return;}
        final int i=pair.index;
        if(i==InputPair.NATIVE+InputPair.SITE){host.close("measured");return;}
        if(!pair.active(i)||armed){host.close("guard");return;}
        onSite=i>=InputPair.NATIVE;
        status.setText((onSite?"Webpagina":"Knop")+"   ·   "+(i+1)+" / "+(InputPair.NATIVE+InputPair.SITE));
        if(!onSite){
            button.setText(label);later(100,()->begin(i));
        }else{
            if(web==null)site();
            button.setVisibility(View.GONE);
            web.setVisibility(View.VISIBLE);
            webReady=false;
            web.loadDataWithBaseURL(WEB+"proef"+i,
                "<!doctype html><meta name='viewport' content='width=device-width, initial-scale=1'>"+
                "<title>Proef"+i+"</title><body style='margin:0;background:#162338'>"+
                "<a style='display:block;color:white;text-align:center;line-height:64px' href='"+WEB+"hit"+i+"'>"+
                label+"</a></body>","text/html","UTF-8",null);
            later(2400,()->{if(pair.active(i)&&!webReady)host.close("loading");});
        }
    }
    private void site(){
        web=new WebView(owner);WebSettings settings=web.getSettings();
        settings.setAllowContentAccess(false);settings.setAllowFileAccess(false);settings.setJavaScriptEnabled(false);
        settings.setBlockNetworkLoads(true);settings.setBlockNetworkImage(true);settings.setSaveFormData(false);
        web.setWebViewClient(new WebViewClient(){
            public void onPageFinished(WebView page,String url){
                int i=pair.index;
                if(page!=web||closed||webReady||!onSite||!(WEB+"proef"+i).equals(url))return;
                webReady=true;page.requestFocus();later(310,()->begin(i));
            }
            @Override public boolean shouldOverrideUrlLoading(WebView w,WebResourceRequest r){
                if(w==web&&r.isForMainFrame())link(r.getUrl().toString());
                return true;
            }
            @Override public boolean shouldOverrideUrlLoading(WebView w,String url){
                if(w==web)link(url);return true;
            }
            private void link(String url){
                if(!closed&&onSite&&(WEB+"hit"+pair.index).equals(url))effect(true);
            }
        });
        body.addView(web,3,new LinearLayout.LayoutParams(-1,dp(80)));
    }
    private void begin(int i){
        if(!focus()||!pair.active(i)){host.close("hidden");return;}
        run=new Live.Run(goal,false,false,SystemClock.elapsedRealtime(),true);
        pair.begin(i,now());read(i,null,0);
    }
    private boolean inside(LiveScreen.Hit h,View v){
        int[] pos=new int[2];v.getLocationOnScreen(pos);
        return v.isShown()&&v.isEnabled()&&h!=null&&h.box!=null&&h.control!=null&&
            h.control.getWindowId()==window&&apps[0].pkg.contentEquals(h.control.getPackageName())&&
            new Rect(pos[0],pos[1],pos[0]+v.getWidth(),pos[1]+v.getHeight()).contains(h.box.centerX(),h.box.centerY())&&
            c.clearTarget(h.box,false);
    }
    private void read(int i,LiveScreen previous,int attempt){
        if(!focus()||armed||!pair.active(i)){host.close("guard");return;}
        pending=LiveScreen.inspect(c,apps,0,run,false,"",false,false,attempt,(s,error)->{
            if(closed)return;
            try{
                pending=null;
                if(!focus()||!pair.active(i)||s==null||error!=null){host.close("scan");return;}
                if(window<0)window=s.window;
                if(window!=s.window||window!=c.targetId||!s.bounds.equals(c.targetBounds)||
                   !s.pkg.equals(apps[0].pkg)||!s.masks.isEmpty()){host.close("window");return;}
                int found=-1;
                for(int n=0;n<s.hits.size();n++){
                    LiveScreen.Hit h=s.hits.get(n);
                    if(!"named".equals(h.option.type)||!label.equals(h.option.label))continue;
                    if(found>=0){host.close("duplicate");return;}
                    found=n;
                }
                LiveScreen.Hit hit=found<0?null:s.hits.get(found);
                if(hit==null||!inside(hit,onSite?web:button)||s.duplicates(hit)!=1||!s.fresh(hit)){
                    if(attempt<3){later(60,()->read(i,null,attempt+1));return;}
                    host.close("target");return;
                }
                if(previous==null){later(0,()->read(i,s,attempt));return;}
                if(!s.key().equals(previous.key())||!hit.same(previous.hits.get(found))||
                   !new Live.Decision("choose",found+1,0,0,"","Proef",true).allowed(goal,s.options,false,false)||
                   !run.reserve(run.tag(),SystemClock.elapsedRealtime(),s.key(),hit.option)||
                   c.window(false,s.pkg,true)==null||!focus()){host.close("changed");return;}
                send(i,hit.control);
            }catch(RuntimeException ex){host.close("read_error");}
        });
    }
    private void send(int i,AccessibilityNodeInfo target){
        boolean plugin=InputPair.route(i)==1;
        if(config==null||!focus()||!pair.active(i)||armed){host.close("guard");return;}
        armed=true;heard=-1;lastCode=0;
        pair.send(i,now());
        if(!plugin){
            if(!target.performAction(AccessibilityNodeInfo.ACTION_CLICK)){host.close("refused");return;}
        }else{
            Intent fire=new Intent(PREFIX+"action.FIRE_SETTING").setClassName(PKG,RECEIVER)
                .addFlags(Intent.FLAG_INCLUDE_STOPPED_PACKAGES)
                .putExtra(PREFIX+"extra.ACTIVITY",editor).putExtra(BUNDLE,config);
            owner.sendOrderedBroadcast(fire,null,new BroadcastReceiver(){
                public void onReceive(Context context,Intent event){
                    if(!closed&&pair.active(i)){
                        heard=i;
                        lastCode=Math.max(-100,Math.min(100,getResultCode()));
                    }
                }
            },ui,0,null,null);
        }
        pair.returned(i,now());
        later(3800,()->{
            if(pair.active(i)){
                host.measure("miss",i,plugin?1:0,armed?0:1,heard==i?1:0,lastCode+100);
                host.close("no_effect");
            }
        });
    }
    private void effect(boolean html){
        if(closed)return;
        try{
            int i=pair.index;
            if(!armed||html!=onSite||!focus()||!pair.active(i)){
                host.close("unexpected");return;
            }
            pair.effect(i,now());armed=false;
            if(html)web.setVisibility(View.GONE);
            button.setVisibility(View.VISIBLE);button.setText("Help");
            if(!button.isHardwareAccelerated()){host.close("render");return;}
            button.getViewTreeObserver().registerFrameCommitCallback(()->{
                if(closed)return;
                try{
                    if(!focus()||!pair.active(i)){host.close("hidden");return;}
                    pair.frame(i,now());complete(i);
                }catch(RuntimeException ex){host.close("render");}
            });
            button.invalidate();
            later(8,()->verify(i,0));
        }catch(RuntimeException ex){host.close("effect");}
    }
    private void verify(int i,int retries){
        if(!focus()||!pair.active(i)){host.close("hidden");return;}
        pending=LiveScreen.inspect(c,apps,0,run,false,"",false,false,retries,(s,error)->{
            if(closed)return;
            try{
                pending=null;
                if(!focus()||!pair.active(i)){host.close("hidden");return;}
                if(s==null||error!=null||s.window!=window||c.targetId!=window||!s.pkg.equals(apps[0].pkg)){
                    host.close("readback");return;
                }
                int idx=s.navigation("Help");
                if(idx<=0||!inside(s.hits.get(idx-1),button)||!s.fresh(s.hits.get(idx-1))||
                   !"Help".contentEquals(button.getText())){
                    if(retries>=5){host.close("unverified");return;}
                    later(32,()->verify(i,retries+1));return;
                }
                pair.checked(i,now());complete(i);
            }catch(RuntimeException ex){host.close("readback");}
        });
    }
    private void complete(int i){
        long[] row=pair.take(i);
        if(row==null)return;
        if(!host.measure("tap",row)){host.close("io");return;}
        run.stop();run=null;
        later(95,this::prepare);
    }
    int seen(){return pair.index;}
    void close(){
        closed=true;armed=editing=false;pair.stop();config=null;ui.removeCallbacksAndMessages(null);
        if(assistant!=null)assistant.close();
        if(run!=null)run.stop();
        if(pending!=null)pending.cancel(true);
        if(panel!=null){try{panel.dismiss();}catch(RuntimeException ignore){}}
        if(web!=null){web.stopLoading();web.destroy();web=null;}
    }
}
