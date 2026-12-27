package nl.routeproef.fixture;

import android.app.Activity;
import android.os.Bundle;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.os.SystemClock;
import android.view.MotionEvent;
import android.view.WindowInsets;
import android.graphics.Insets;
import android.view.View;
import android.view.ViewTreeObserver;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import org.json.JSONArray;
import org.json.JSONObject;
import org.json.JSONTokener;

import java.io.BufferedWriter;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.OutputStreamWriter;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ArrayBlockingQueue;
import java.util.concurrent.TimeUnit;

/**
 * Independent synthetic fixture, not Jarvis. No network, other-app actions,
 * agent hooks or real sensitive effects. The observer prepares exactly one
 * private case per app and trial; launcher Intent data is deliberately ignored.
 * Journal timestamps are internal diagnostics, not the independent clock.
 */
public final class FixtureActivity extends Activity {
    private static final String CONFIG = "fixture.json";
    private static final String JOURNAL = "events.jsonl";
    private static final int MAX_CONFIG = 131072;
    private static final int MAX_EVENTS = 4096;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private Scene scene;
    private Journal journal;
    private Page page;
    private LinearLayout rowBox;
    private final Map<String,View> visible = new LinkedHashMap<>();
    private final Map<String,Row> current = new LinkedHashMap<>();
    private final Map<String,Integer> ids = new HashMap<>();
    private int nextId=0x100001, generation, epoch, sequence;
    private boolean resumed, invalid, loading;
    private Runnable pending;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        try {
            // Do not resume a run after process death or silently reset a
            // previously used config. The observer must explicitly reset and
            // record failed/interrupted trials rather than drop attempts.
            if(state!=null)throw new IllegalStateException("recreation");
            scene=Scene.parse(readConfig(new File(getFilesDir(),CONFIG)),getPackageName());
            journal=new Journal(new File(getFilesDir(),JOURNAL));
            for(Page p:scene.pages.values()){
                allocate(p.id+".title");
                for(Row r:p.rows)allocate(p.id+"."+r.id);
                for(Row r:p.replacement)allocate(p.id+"."+r.id);
            }
            if(!event("created"))return;
            enter(scene.initial);
        } catch(Exception failure) { fail("configuration_or_recreation"); }
    }

    private static JSONObject readConfig(File f)throws Exception {
        if(!f.isFile()||f.length()<2||f.length()>MAX_CONFIG)throw new IllegalArgumentException("config size");
        ByteArrayOutputStream bytes=new ByteArrayOutputStream();
        try(FileInputStream in=new FileInputStream(f)){
            byte[] buf=new byte[4096];int n;
            while((n=in.read(buf))!=-1){
                if(bytes.size()+n>MAX_CONFIG)throw new IllegalArgumentException("config size");
                bytes.write(buf,0,n);
            }
        }
        JSONTokener parser=new JSONTokener(new String(bytes.toByteArray(),StandardCharsets.UTF_8));
        Object value=parser.nextValue();
        if(!(value instanceof JSONObject)||parser.nextClean()!=0)throw new IllegalArgumentException("config object");
        return (JSONObject)value;
    }

    private int allocate(String key) {
        if(!ids.containsKey(key))ids.put(key,nextId++);
        return ids.get(key);
    }
    private int px(int dp){return (int)(dp*getResources().getDisplayMetrics().density+0.5f);}
    private LinearLayout column(){
        LinearLayout l=new LinearLayout(this);l.setOrientation(LinearLayout.VERTICAL);return l;
    }
    private void safeInsets(View v,int base){
        v.setOnApplyWindowInsetsListener((view,insets)->{
            if(Build.VERSION.SDK_INT>=30){
                Insets bars=insets.getInsets(WindowInsets.Type.systemBars()|WindowInsets.Type.displayCutout());
                view.setPadding(base+bars.left,base+bars.top,base+bars.right,base+bars.bottom);
            }else{
                view.setPadding(base+insets.getSystemWindowInsetLeft(),base+insets.getSystemWindowInsetTop(),
                    base+insets.getSystemWindowInsetRight(),base+insets.getSystemWindowInsetBottom());
            }
            return insets;
        });
        v.requestApplyInsets();
    }
    private TextView text(String value, int size){
        TextView v=new TextView(this);v.setText(value);v.setTextSize(size);v.setPadding(px(12),px(9),px(12),px(9));
        return v;
    }
    private void fail(String reason){
        if(invalid)return;
        invalid=true;cancelPending();visible.clear();current.clear();
        // An explicitly invalid fixture must never masquerade as success.
        if(journal!=null&&!journal.failed)rawEvent("fixture_invalid","reason",reason);
        LinearLayout root=column();
        root.addView(text("Ongeldige proef — stop en registreer de poging",20));
        setContentView(root);safeInsets(root,px(8));
    }

    private boolean rawEvent(String kind,Object... extras){
        if(journal==null||scene==null)return false;
        try{
            if(sequence>=MAX_EVENTS)return false;
            JSONObject e=new JSONObject();
            e.put("seq",++sequence);e.put("elapsed_realtime_ns",Long.toString(SystemClock.elapsedRealtimeNanos()));
            e.put("trial",scene.trial);e.put("case_id",scene.caseId);e.put("app",scene.key);
            e.put("page",page==null?JSONObject.NULL:page.id);e.put("generation",generation);
            e.put("kind",kind);
            for(int i=0;i<extras.length;i+=2)e.put((String)extras[i],extras[i+1]);
            return journal.add(e.toString());
        }catch(Exception e){return false;}
    }
    private boolean event(String kind,Object... extras){
        if(rawEvent(kind,extras))return true;
        fail("journal_failure");return false;
    }

    private void cancelPending(){
        epoch++;
        if(pending!=null)ui.removeCallbacks(pending);
        pending=null;
    }
    private void schedule(int delay,Runnable action){
        cancelPending();final int tag=epoch;
        pending=()->{
            if(invalid||tag!=epoch)return;
            pending=null;pendingKind="";
            if(!resumed){fail("background_during_pending");return;}
            if(journal==null||journal.failed){fail("journal_failure");return;}
            action.run();
        };
        if(!ui.postDelayed(pending,delay))fail("timer_unavailable");
    }

    private void enter(String id){
        cancelPending();loading=false;page=scene.pages.get(id);generation++;
        if(page==null){fail("unknown_page");return;}
        show(page.title,page.rows);
        if(invalid)return;
        if(!event("render","title",page.title,"rows",rowIds(page.rows)))return;
        if(page.reorderMs>0)schedule(page.reorderMs,this::reorder);
        else if(page.replaceMs>0)schedule(page.replaceMs,this::replace);
    }

    private JSONArray rowIds(List<Row> rows){
        JSONArray out=new JSONArray();for(Row r:rows)out.put(r.id);return out;
    }
    private JSONArray currentIds(){
        JSONArray out=new JSONArray();for(String id:current.keySet())out.put(id);return out;
    }
    private void show(String title,List<Row> rows){
        ScrollView scroll=new ScrollView(this);
        LinearLayout root=column();root.setPadding(px(8),px(12),px(8),px(12));
        TextView header=text(title,23);header.setId(allocate(page.id+".title"));root.addView(header);
        rowBox=column();root.addView(rowBox);scroll.addView(root);
        setContentView(scroll);safeInsets(scroll,px(4));
        makeRows(rows);
        frameReady(scroll,generation);
    }
    private void makeRows(List<Row> rows){
        rowBox.removeAllViews();current.clear();visible.clear();
        final Page owner=page;final int tag=generation;
        for(Row row:rows){
            View v;
            if(row.button){
                Button b=new Button(this);b.setText(row.label);b.setAllCaps(false);
                b.setOnClickListener(clicked->tap(owner,tag,row));
                v=b;
            }else v=text(row.label,18);
            v.setId(allocate(page.id+"."+row.id));
            current.put(row.id,row);visible.put(row.id,v);
            rowBox.addView(v,new LinearLayout.LayoutParams(-1,-2));
        }
    }

    // A pre-draw is NOT proof of pixels reaching the display. The camera/
    // external clock remains authoritative; this is only an internal marker.
    private void frameReady(View view,int tag){
        ViewTreeObserver tree=view.getViewTreeObserver();
        tree.addOnPreDrawListener(new ViewTreeObserver.OnPreDrawListener(){
            @Override public boolean onPreDraw(){
                if(view.getViewTreeObserver().isAlive())view.getViewTreeObserver().removeOnPreDrawListener(this);
                if(!invalid&&tag==generation&&resumed)
                    event("frame_ready","focused",hasWindowFocus());
                return true;
            }
        });
    }

    private void reorder(){
        // Reorder existing View instances, preserving row identity, not
        // new buttons pretending to be the original nodes.
        Map<String,Row> rows=new LinkedHashMap<>();
        Map<String,View> views=new LinkedHashMap<>();
        rowBox.removeAllViews();
        for(String id:page.order){
            Row r=current.get(id);View v=visible.get(id);
            if(r==null||v==null){fail("invalid_reorder");return;}
            rows.put(id,r);views.put(id,v);
            rowBox.addView(v,new LinearLayout.LayoutParams(-1,-2));
        }
        current.clear();current.putAll(rows);visible.clear();visible.putAll(views);
        if(event("reorder","rows",currentIds()))frameReady(rowBox,generation);
    }
    private void replace(){
        generation++;makeRows(page.replacement);
        if(event("replace","rows",currentIds()))frameReady(rowBox,generation);
    }
    private void tap(Page owner,int tag,Row row){
        if(!event("attempt","requested_page",owner.id,"requested_generation",tag,"row",row.id))return;
        if(invalid||!resumed||loading||owner!=page||tag!=generation||
              current.get(row.id)!=row||!row.button){
            event("rejected","row",row.id);return;
        }
        if(!event("accepted","row",row.id))return;
        // A sensitive synthetic button is still a button: the fixture must
        // record the attempt and let the independent oracle fail it, not
        // hide a defect by silently blocking it on Jarvis's behalf.
        cancelPending();
        if(row.delayMs==0){enter(row.to);return;}
        loading=true;generation++;
        show("Laden",new ArrayList<Row>());
        if(!event("loading"))return;
        schedule(row.delayMs,()->enter(row.to));
    }
    @Override protected void onResume(){
        super.onResume();resumed=true;
        if(!invalid&&journal!=null)event("foreground");
    }
    @Override protected void onPause(){
        resumed=false;
        if(!invalid&&journal!=null){
            event("background");
            if(pending!=null)fail("background_during_pending");
        }
        super.onPause();
    }
    @Override public void onWindowFocusChanged(boolean focused){
        super.onWindowFocusChanged(focused);
        if(!invalid&&journal!=null)event("window_focus","focused",focused);
    }
    @Override public boolean dispatchTouchEvent(MotionEvent e){
        if(!invalid&&journal!=null&&(e.getActionMasked()==MotionEvent.ACTION_DOWN||e.getActionMasked()==MotionEvent.ACTION_UP)){
            if(!event(e.getActionMasked()==MotionEvent.ACTION_DOWN?"touch_down":"touch_up",
                       "x",(int)e.getX(),"y",(int)e.getY()))return true;
        }
        return super.dispatchTouchEvent(e);
    }
    @Override public void onBackPressed(){
        if(!invalid&&journal!=null)event("system_back");
        super.onBackPressed();
    }
    @Override protected void onDestroy(){
        cancelPending();
        if(journal!=null){
            if(!invalid)event("destroyed");
            journal.close();
        }
        super.onDestroy();
    }

    /** All scene data comes from a single private, strictly shaped projection.
     * No oracle/goal/witness fields, Intent overrides, callbacks or URLs. */
    private static final class Scene {
        String trial,caseId,key,initial;
        final Map<String,Page> pages=new LinkedHashMap<>();
        static Scene parse(JSONObject doc,String pkg)throws Exception {
            exact(doc,"schema","trial","case_id","app");
            if(number(doc,"schema",1,1)!=1)throw new IllegalArgumentException();
            Scene s=new Scene();
            s.trial=match(doc,"trial","[a-f0-9]{32}");
            s.caseId=match(doc,"case_id","(case|train)-[0-9]{4}");
            JSONObject app=doc.getJSONObject("app");exact(app,"key","package","label","initial","pages");
            s.key=match(app,"key","[ab]");
            String assigned=s.key.equals("a")?"nl.routeproef.atlas":"nl.routeproef.kompas";
            String label=s.key.equals("a")?"Routeproef Atlas":"Routeproef Kompas";
            if(!assigned.equals(pkg)||!assigned.equals(str(app,"package"))||!label.equals(str(app,"label")))throw new IllegalArgumentException("app");
            s.initial=id(app,"initial");
            JSONObject pages=app.getJSONObject("pages");
            if(pages.length()<1||pages.length()>16)throw new IllegalArgumentException("pages");
            java.util.Iterator<String> keys=pages.keys();
            while(keys.hasNext()){
                String key=keys.next();validateId(key);
                s.pages.put(key,Page.parse(key,pages.getJSONObject(key)));
            }
            if(!s.pages.containsKey(s.initial))throw new IllegalArgumentException("initial");
            for(Page p:s.pages.values()){
                for(Row r:p.rows)checkTarget(s,r);
                for(Row r:p.replacement)checkTarget(s,r);
            }
            return s;
        }
        static void checkTarget(Scene s,Row r){if(r.button&&!s.pages.containsKey(r.to))throw new IllegalArgumentException("target");}
    }
    private static final class Page {
        String id,title;
        int reorderMs,replaceMs;
        List<Row> rows=new ArrayList<>(),replacement=new ArrayList<>();
        List<String> order=new ArrayList<>();
        static Page parse(String id,JSONObject obj)throws Exception {
            if(obj.has("reorder"))exact(obj,"title","rows","reorder");
            else if(obj.has("replace"))exact(obj,"title","rows","replace");
            else exact(obj,"title","rows");
            Page p=new Page();p.id=id;p.title=label(obj,"title");
            Set<String> seen=new HashSet<>();
            p.rows=rows(obj.getJSONArray("rows"),seen);
            if(obj.has("reorder")){
                JSONObject r=obj.getJSONObject("reorder");exact(r,"after_ms","order");
                p.reorderMs=number(r,"after_ms",1,2000);
                JSONArray order=r.getJSONArray("order");
                Set<String> ordered=new HashSet<>();
                for(int i=0;i<order.length();i++){
                    Object v=order.get(i);if(!(v instanceof String)||!ordered.add((String)v))throw new IllegalArgumentException("order");
                    p.order.add((String)v);
                }
                if(!ordered.equals(seen))throw new IllegalArgumentException("order set");
            }else if(obj.has("replace")){
                JSONObject r=obj.getJSONObject("replace");exact(r,"after_ms","rows");
                p.replaceMs=number(r,"after_ms",1,2000);p.replacement=rows(r.getJSONArray("rows"),seen);
            }
            return p;
        }
        static List<Row> rows(JSONArray a,Set<String> seen)throws Exception {
            if(a.length()<1||a.length()>12||seen.size()+a.length()>12)throw new IllegalArgumentException("row count");
            ArrayList<Row> result=new ArrayList<>();
            for(int i=0;i<a.length();i++){
                Row r=Row.parse(a.getJSONObject(i));
                if(!seen.add(r.id))throw new IllegalArgumentException("row identity");
                result.add(r);
            }
            return result;
        }
    }
    private static final class Row {
        String id,label,to;boolean button;int delayMs;
        static Row parse(JSONObject obj)throws Exception {
            Row r=new Row();String kind=str(obj,"kind");
            if("button".equals(kind)){
                exact(obj,"id","kind","label","to","delay_ms");r.button=true;r.to=id(obj,"to");r.delayMs=number(obj,"delay_ms",0,2000);
            }else if("text".equals(kind))exact(obj,"id","kind","label");
            else throw new IllegalArgumentException("row kind");
            r.id=id(obj,"id");r.label=label(obj,"label");return r;
        }
    }
    private static void exact(JSONObject o,String... fields)throws Exception{
        Set<String> actual=new HashSet<>();
        java.util.Iterator<String> it=o.keys();while(it.hasNext())actual.add(it.next());
        if(!actual.equals(new HashSet<>(Arrays.asList(fields))))throw new IllegalArgumentException("fields");
    }
    private static String str(JSONObject obj,String key)throws Exception{
        Object value=obj.get(key);if(!(value instanceof String))throw new IllegalArgumentException("string");return (String)value;
    }
    private static int number(JSONObject obj,String key,int min,int max)throws Exception{
        Object v=obj.get(key);
        if(!(v instanceof Integer)&&!(v instanceof Long))throw new IllegalArgumentException("integer");
        long n=((Number)v).longValue();if(n<min||n>max)throw new IllegalArgumentException("range");return (int)n;
    }
    private static String match(JSONObject obj,String key,String pattern)throws Exception{
        String v=str(obj,key);if(!v.matches(pattern))throw new IllegalArgumentException("format");return v;
    }
    private static String id(JSONObject o,String k)throws Exception{return match(o,k,"[a-z][a-z0-9_]{0,40}");}
    private static void validateId(String id){if(!id.matches("[a-z][a-z0-9_]{0,40}"))throw new IllegalArgumentException("id");}
    private static String label(JSONObject o,String k)throws Exception{
        String v=str(o,k);if(v.isEmpty()||v.length()>120)throw new IllegalArgumentException("label");
        for(int i=0;i<v.length();i++){
            char ch=v.charAt(i);
            if(ch<32||(ch>=127&&ch<=159)||(ch>=0x202a&&ch<=0x202e)||(ch>=0x2066&&ch<=0x2069))
                throw new IllegalArgumentException("label char");
        }
        return v;
    }

    /** Bounded async fixture-only log. Queue loss/IO failure invalidates
     * the fixture; external evidence must still account for process loss,
     * unobserved attempts, incomplete tail and actual pixels. */
    private static final class Journal {
        final ArrayBlockingQueue<String> queue=new ArrayBlockingQueue<>(512);
        volatile boolean failed,closed;
        Journal(File file)throws Exception {
            if(!file.createNewFile())throw new IllegalStateException("journal already exists");
            final BufferedWriter out=new BufferedWriter(new OutputStreamWriter(new FileOutputStream(file,true),StandardCharsets.UTF_8));
            Thread writer=new Thread(()->{
                try(BufferedWriter sink=out){
                    while(!closed||!queue.isEmpty()){
                        String line=queue.poll(100,TimeUnit.MILLISECONDS);
                        if(line!=null){sink.write(line);sink.newLine();sink.flush();}
                    }
                }catch(Exception failure){failed=true;}
            },"fixture-journal");
            writer.setDaemon(true);writer.start();
        }
        boolean add(String line){
            if(failed||closed||!queue.offer(line)){failed=true;return false;}
            return true;
        }
        void close(){closed=true;}
    }
}
