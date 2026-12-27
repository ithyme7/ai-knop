package nl.lokaal.aiknop;

import android.content.*;
import android.content.pm.ProviderInfo;
import android.net.Uri;
import android.os.*;
import android.provider.DocumentsContract;
import android.system.Os;
import android.system.OsConstants;
import android.widget.Toast;
import java.io.*;
import java.util.*;
import org.json.*;

/** One temporary capability, opened by Termux for one private regular file.
 * No general storage access, listening port, exported command or shell interface.
 * All state transitions after the initial file open run on the UI looper. */
final class ModelLink {
    static final String ACTION="nl.lokaal.aiknop.KOPPEL";
    private static final Handler ui=new Handler(Looper.getMainLooper());
    private static int connecting;
    private static ModelLink current;
    private final DirectAccess approvals=new DirectAccess();
    static DirectAccess approvals(){return live()?current.approvals:null;}
    static void forgetApps(){if(current!=null)current.approvals.forget();}
    static void forgetImages(){if(current!=null)current.approvals.forgetImages();}
    private final ParcelFileDescriptor file;
    private final String key;
    private final long expires,until;
    private final TaskLease lease;
    private int seq;
    private boolean ready,closed,live,photos,advice,advising,cancelStartup;
    static boolean canAdvise(){return live()&&current.advice;}
    interface Photo {void done(PhotoCard result,String error);}
    private Photo picture;
    private Note note;
    private boolean notes;
    private boolean reporting,reported;
    private final Runnable change=this::reportControls;
    static void controlsChanged(){
        ModelLink c=current;
        if(c==null||c.closed)return;
        ui.removeCallbacks(c.change);
        ui.postDelayed(c.change,250);
    }
    private void reportControls(){
        if(current!=this||!reporting||!ready()||closed||SystemClock.elapsedRealtime()>=until)return;
        Controls s=Controls.instance;
        if(reported==(s!=null))return;
        if(listener!=null||step!=null||picture!=null||note!=null){
            ui.postDelayed(change,700);return;
        }
        try{
            write("availability",new JSONObject().put("controls",s!=null)
                .put("capture",s!=null&&LiveImage.available(s)));
            reported=s!=null;
        }catch(Exception e){close(true);}
    }
    static boolean photos(){return ready()&&current.photos;}
    private final byte[] frame=new byte[LinkFrame.SLOT];
    private final Handler poll=new Handler(Looper.getMainLooper());
    private final ReplyWake replyWake=new ReplyWake(poll);
    interface Callback {void done(LinkFrame.Result result, String failure);}
    interface Step {void done(Live.Decision decision,String failure);}
    private Step step;
    private Callback listener;
    private String planning;
    private List<String> names=Collections.emptyList();
    private ModelLink(ParcelFileDescriptor file,String key,long expires){
        this.file=file;this.key=key;this.expires=expires;
        long remaining=expires-System.currentTimeMillis();
        if(remaining<1000||remaining>LinkFrame.LIFE)throw new IllegalArgumentException();
        until=SystemClock.elapsedRealtime()+remaining;
        lease=new TaskLease(until);
    }
    static boolean ready(){return current!=null && current.ready && current.valid();}
    static boolean live(){return ready()&&current.live;}
    static boolean trialReady(){return live()&&current.free();}
    static boolean ownsTrial(String run){return live()&&current.lease.owns(run);}
    static boolean canContinue(String run){return live()&&current.free()&&current.lease.owns(run);}
    static String status(){
        if(ready())return SystemClock.elapsedRealtime()>=current.until?"Alleen je lopende taak":
            "Codex verbonden  ·  "+Math.max(1,(current.until-SystemClock.elapsedRealtime()+59999)/60000)+" min";
        if(current!=null && !current.ready && !current.closed)return "Koppelen met Codex…";
        return "Koppel via Termux  ·  AI → L";
    }
    private boolean valid(){
        if(closed||!lease.available(SystemClock.elapsedRealtime()))return false;
        try{return file.getStatSize()>LinkFrame.OFFSET;}
        catch(Exception e){return false;}
    }
    private java.lang.ref.WeakReference<Main> returning;
    static void connect(Main ctx,Intent i){
        final Context app=ctx.getApplicationContext();
        final Uri u=i.getData();
        final int flags=Intent.FLAG_GRANT_READ_URI_PERMISSION|Intent.FLAG_GRANT_WRITE_URI_PERMISSION;
        final String authority="com.termux.documents";
        try{
            if(!ACTION.equals(i.getAction())||u==null||!"content".equals(u.getScheme())||
                !authority.equals(u.getAuthority())||(i.getFlags()&flags)!=flags)throw new IOException();
            ProviderInfo p=app.getPackageManager().resolveContentProvider(authority,0);
            String path=DocumentsContract.getDocumentId(u);
            String key=LinkFrame.key(path);
            if(p==null||!"com.termux".equals(p.packageName)||key==null||
                !DocumentsContract.buildDocumentUri(authority,path).equals(u))throw new IOException();
            // A replacement may reconnect the existing link. Keep the
            // ongoing notification, but do not open a new composer or demo.
            final java.lang.ref.WeakReference<Main> owner=ctx.returningLink?new java.lang.ref.WeakReference<>(ctx):null;
            final int ticket=++connecting;
            new Thread(()->{
                ParcelFileDescriptor fd=null;
                try{
                    fd=app.getContentResolver().openFileDescriptor(u,"rw");
                    if(fd==null || !OsConstants.S_ISREG(Os.fstat(fd.getFileDescriptor()).st_mode)||
                       fd.getStatSize()>LinkFrame.OFFSET+LinkFrame.LIMIT+5)throw new IOException();
                    // This initial greeting precedes version negotiation.
                    JSONObject h=read(fd,new byte[LinkFrame.LIMIT+5],false);
                    if(h==null||h.getInt("v")!=1||!h.getString("key").equals(key)||
                       !"hello".equals(h.getString("kind"))||h.getInt("seq")!=0)throw new IOException();
                    ModelLink link=new ModelLink(fd,key,h.getLong("expires"));
                    link.returning=owner;
                    fd=null;
                    ui.post(()->{
                        if(ticket!=connecting){link.close(false);return;}
                        if(current!=null)current.close(true);
                        current=link;
                        link.handshake(app);
                    });
                }catch(Exception e){
                    if(fd!=null)try{fd.close();}catch(IOException ignored){}
                    ui.post(()->{if(ticket==connecting)failed(app);});
                }
            },"AI-koppeling").start();
        }catch(Exception e){failed(app);}
    }
    private static void failed(Context app){
        Toast.makeText(app,"Koppelen mislukt. Kies in Termux AI → L.",Toast.LENGTH_LONG).show();
        Bubble.signal();
    }
    private static JSONObject read(ParcelFileDescriptor fd,byte[] buffer,boolean checked)throws Exception{
        int size=Os.pread(fd.getFileDescriptor(),buffer,0,buffer.length,LinkFrame.OFFSET);
        if(checked&&!LinkFrame.intact(buffer,size))return null;
        String raw=LinkFrame.decode(buffer,size);
        if(raw==null)return null;
        try{return new JSONObject(raw);}catch(JSONException malformed){return null;}
    }
    private final Brief.Memo longBody=new Brief.Memo();
    private void write(String kind,JSONObject payload)throws Exception{
        if(!valid()||!lease.accept(SystemClock.elapsedRealtime(),kind,payload.optString("run",null),
            payload.optInt("tick",0),payload.optBoolean("task",false)))throw new IOException();
        String bodyRun="step".equals(kind)?payload.optString("run",null):null;
        if(bodyRun==null)longBody.clear();
        payload.put("kind",kind).put("key",key).put("v",1).put("seq",++seq);
        String field="assistant".equals(kind)||"chat".equals(kind)?"question":
            "step".equals(kind)||"advice".equals(kind)||"note".equals(kind)?"goal":null;
        if(field!=null){
            String now=payload.getString(field);
            JSONObject prior=payload.optJSONObject("prior");
            String old=prior==null?"":prior.getString("goal");
            if(Brief.external(now,old)){
                byte[] blob=bodyRun!=null?longBody.encode(seq,bodyRun,now,old):Brief.encode(seq,now,old);
                try{
                    if(Os.pwrite(file.getFileDescriptor(),blob,0,blob.length,Brief.OFFSET)!=blob.length)throw new IOException();
                    payload.put("body",new JSONArray().put(blob.length).put(Brief.checksum(blob))).put(field,"");
                    if(prior!=null)prior.put("goal","");
                }finally{if(bodyRun==null)Arrays.fill(blob,(byte)0);}
            }else longBody.clear();
        }
        String raw=payload.toString();
        // Optional read-only labels must never displace a choice, the goal,
        // evidence, a permission boundary or the diagnostics trail.
        if(payload.has("readout")&&raw.getBytes(java.nio.charset.StandardCharsets.UTF_8).length>LinkFrame.LIMIT-800){
            payload.remove("readout");raw=payload.toString();
        }
        if(payload.has("regions")&&raw.getBytes(java.nio.charset.StandardCharsets.UTF_8).length>LinkFrame.LIMIT-800){
            payload.remove("regions");raw=payload.toString();
        }
        if(payload.has("testShape")&&raw.getBytes(java.nio.charset.StandardCharsets.UTF_8).length>LinkFrame.LIMIT-800){
            payload.remove("testShape");raw=payload.toString();
        }
        byte[] packet="step".equals(kind)||"stop".equals(kind)?trail.frame(raw):LinkFrame.encode(raw);
        byte[] slot=LinkFrame.slot(packet);
        try{
            if(Os.pwrite(file.getFileDescriptor(),slot,0,slot.length,0)!=slot.length)throw new IOException();
        }finally{Arrays.fill(packet,(byte)0);Arrays.fill(slot,(byte)0);}
    }
    private JSONObject received()throws Exception{
        JSONObject r=read(file,frame,true);
        if(r==null || r.optInt("v")!=1 || !key.equals(r.optString("key"))||
            r.optLong("expires")!=expires || r.optInt("seq",-1)!=seq)return null;
        return r;
    }
    private void endLink(){
        if(current!=this||closed)return;
        long left=lease.deadline()-SystemClock.elapsedRealtime();
        if(left>0)ui.postDelayed(this::endLink,left);else close(true);
    }
    private void handshake(Context ctx){
        try{
            Controls service=Controls.instance;
            reported=service!=null;
            long version=ctx.getPackageManager().getPackageInfo(ctx.getPackageName(),0).getLongVersionCode();
            replyWake.watch(file.getFd());
            write("link",new JSONObject().put("client",version).put("controls",service!=null)
                .put("capture",service!=null&&LiveImage.available(service)));
            Bubble.signal();
            ui.postDelayed(this::endLink,Math.max(1,until-SystemClock.elapsedRealtime()));
            await(ctx,SystemClock.elapsedRealtime()+6500);
        }catch(Exception e){close(false);failed(ctx);}
    }
    private void await(Context ctx,long deadline){
        if(closed||current!=this)return;
        try{
            if(!valid()||SystemClock.elapsedRealtime()>=deadline)throw new IOException();
            JSONObject r=received();
            if(r!=null && "ready".equals(r.optString("kind"))){
                live=r.optInt("live")==1;notes=r.optInt("notes")==1;photos=r.optInt("photo")==1;advice=r.optInt("advice")==1;ready=true;Bubble.signal();
                testLog=r.optInt("testlog")==1;
                reporting=r.optInt("availability")==1;
                controlsChanged();
                ConnectionService.keep(ctx);
                if(returning!=null){
                    Main parent=returning.get();returning=null;
                    if(r.optInt("updates")==1)watchUpdates(ctx);
                    if(parent!=null&&!parent.isFinishing()&&!parent.isDestroyed())parent.finish();
                    return;
                }
                Toast.makeText(ctx,"Codex verbonden",Toast.LENGTH_SHORT).show();
                final String startup=r.optString("startup","");
                if("persoonlijk".equals(startup)){
                    SharedPreferences settings=ctx.getSharedPreferences("controls",0);
                    if(!settings.contains("autoImage"))settings.edit().putBoolean("autoImage",true).apply();
                    Bubble.signal();
                }
                if(r.optInt("updates")==1)watchUpdates(ctx);
                if(live&&!startup.isEmpty())ui.postDelayed(()->startPanel(startup,0),140);
            }else replyWake.schedule(()->await(ctx,deadline),140);
        }catch(Exception e){close(false);failed(ctx);}
    }
    private void startPanel(String startup,int attempt){
        if(current!=this||!ready()||cancelStartup)return;
        if(!Main.foreground()){
            if(attempt<8)ui.postDelayed(()->startPanel(startup,attempt+1),95);
            return;
        }
        Controls service=Controls.instance;
        if(service!=null&&service.mode==Controls.CARD&&service.helper.resultVisible&&!service.live.active())service.cancel(null);
        if(Controls.busy())return;
        if("updates".equals(startup)||"persoonlijk".equals(startup)){Main.active.configureUpdates();return;}
        if("proef".equals(startup))LiveLab.launch(Main.active,true);
        else if("keten".equals(startup))LiveLab.launchChain(Main.active);
        else if("snel".equals(startup))LiveLab.launchSpeed(Main.active);
        else if("omweg".equals(startup))LiveLab.launchDetour(Main.active);
        else if("beeld".equals(startup))LiveLab.previewColor(Main.active);
        else if("live".equals(startup))Main.active.liveText();
    }
    private int updateState;
    static void reportUpdates(Context ctx){
        ModelLink c=current;
        if(c==null||!ready())return;
        int state=!SelfUpdate.enabled(ctx)?1:SelfUpdate.permitted(ctx)?3:2;
        if(c.updateState==state)return;
        try{
            if(Os.pwrite(c.file.getFileDescriptor(),new byte[]{(byte)state},0,1,30720)==1)c.updateState=state;
        }catch(Exception ignored){}
    }
    private void watchUpdates(Context ctx){
        if(current!=this||!ready())return;
        reportUpdates(ctx);
        if(updateState==3&&free())SelfUpdate.check(ctx,file,()->current==this&&ready()&&free());
        ui.postDelayed(()->watchUpdates(ctx),15000);
    }
    private boolean free(){return listener==null&&step==null&&picture==null&&note==null;}
    static void ask(String question,List<String> labels,boolean follow,Callback reply){
        ask(question,labels,follow,null,reply);
    }
    private void discardImages(){
        try{if(!closed && file.getStatSize()>MediaPlan.OFFSET)Os.ftruncate(file.getFileDescriptor(),MediaPlan.OFFSET);}
        catch(Exception ignored){}
    }
    private JSONArray attach(Frames frames)throws Exception{
        JSONArray sizes=new JSONArray();
        discardImages();
        if(frames==null)return sizes;
        if(frames.images.size()<1||frames.images.size()>3)throw new IOException();
        int offset=MediaPlan.OFFSET;
        for(byte[] b:frames.images){
            if(b.length==0 || b.length>MediaPlan.MAX_BYTES||
                Os.pwrite(file.getFileDescriptor(),b,0,b.length,offset)!=b.length)throw new IOException();
            offset+=b.length;sizes.put(b.length);
        }
        return sizes;
    }
    static void ask(String question,List<String> labels,boolean follow,Frames frames,Callback reply){
        send(question,labels,follow,frames,false,reply);
    }
    // Only the handshake and a local history request may change this flag.
    private boolean testLog;
    private int historySeq=-1;
    static boolean testActive(){return live()&&current.testLog;}
    static void history(int option,Callback reply){
        if(!live()||option<1||option>11){reply.done(null,"Gebruik ai logs in Termux.");return;}
        ModelLink c=current;
        if(c.listener!=null||c.step!=null||c.picture!=null||c.note!=null){
            reply.done(null,"Er loopt al een opdracht.");return;
        }
        c.listener=reply;c.names=Collections.emptyList();c.advising=false;c.planning=null;
        try{
            c.write("history",new JSONObject().put("option",option));
            c.historySeq=c.seq;
            int id=c.seq;long deadline=SystemClock.elapsedRealtime()+8000;
            c.replyWake.schedule(()->c.waitForAnswer(id,deadline),35);
        }catch(Exception e){c.close(false);}
    }
    static void chat(String question,String thread,Callback reply){
        chat(question,thread,false,reply);
    }
    static void chat(String question,String thread,boolean route,Callback reply){
        if(!ready()){reply.done(null,"Koppel via AI → l. Je tekst blijft staan.");return;}
        ModelLink c=current;
        if(c.listener!=null||c.step!=null||c.picture!=null||c.note!=null){reply.done(null,"Er loopt al een opdracht.");return;}
        String local=GoalInput.localReason(question);
        if(!local.isEmpty()){reply.done(null,local);return;}
        c.listener=reply;c.names=Collections.emptyList();c.advising=false;c.planning=null;
        try{
            c.write(route?"assistant":"chat",new JSONObject().put("question",question).put("thread",thread));
            c.waitForAnswer(c.seq,SystemClock.elapsedRealtime()+88000,route);
        }catch(Exception e){c.close(false);}
    }
    interface Note {
        void progress(int done,int total,int words,int target);
        void finish(String text,int words,String answer,boolean ask);
    }
    static void writeNote(String goal,String detail,Note callback){
        if(!ready()||!current.notes){
            callback.finish(null,0,"Koppel opnieuw via Termux om een notitie te schrijven.",false);return;
        }
        ModelLink c=current;
        if(c.listener!=null||c.step!=null||c.picture!=null||c.note!=null||!NoteRequest.accepts(goal)){
            callback.finish(null,0,"Rond eerst de lopende vraag af.",false);return;
        }
        c.note=callback;
        try{
            c.discardImages();
            c.write("note",new JSONObject().put("goal",goal).put("detail",detail));
            c.waitNote(c.seq,SystemClock.elapsedRealtime()+1550000,-1);
        }catch(Exception e){c.close(true);}
    }
    private void waitNote(int id,long end,int shown){
        if(closed||seq!=id||note==null)return;
        try{
            if(!valid()||SystemClock.elapsedRealtime()>=end)throw new IOException();
            JSONObject o=received();
            String kind=o==null?"busy":o.getString("kind");
            if("busy".equals(kind)||"writing".equals(kind)){
                int n="writing".equals(kind)?o.getInt("done"):shown;
                if(n>shown)note.progress(n,o.getInt("total"),o.getInt("words"),o.getInt("target"));
                replyWake.schedule(()->waitNote(id,end,n),560);return;
            }
            if(!"note".equals(kind)&&!"error".equals(kind))throw new IOException();
            String text=null,answer=o.optString("answer");
            int size=o.optInt("size",0),words=o.optInt("words",0);
            if("note".equals(kind)&&size>0&&size<=NoteRequest.MAX_BYTES&&words>0){
                byte[] data=new byte[size];
                try{
                    if(Os.pread(file.getFileDescriptor(),data,0,size,MediaPlan.OFFSET)!=size)throw new IOException();
                    text=NoteRequest.decode(data);
                }finally{Arrays.fill(data,(byte)0);}
            }else if(!Assistant.clean(answer,1000))throw new IOException();
            Note done=note;note=null;discardImages();Arrays.fill(frame,(byte)0);
            done.finish(text,words,answer,"note".equals(kind)&&o.optBoolean("clarify",false));
        }catch(Exception e){close(true);}
    }
    static void plan(String goal,Callback reply){
        if(!Goal.permitted(goal)){reply.done(null,"Geen geschikte opdracht voor de taakmodus.");return;}
        send(goal,Collections.emptyList(),false,null,true,reply);
    }
    private static void send(String question,List<String> labels,boolean follow,Frames frames,boolean plan,Callback reply){
        if(!ready()){reply.done(null,"Kies in Termux AI → L en probeer opnieuw.");return;}
        ModelLink link=current;
        if(link.listener!=null||link.step!=null||link.picture!=null||link.note!=null){reply.done(null,"Er loopt al een vraag.");return;}
        if(!Assistant.clean(question,400)||labels.size()>Assistant.LIMIT){
            reply.done(null,"Controleer je vraag.");return;
        }
        for(String s:labels)if(s==null||!s.equals(Assistant.label(s))){
            reply.done(null,"Controleer de knopnamen.");return;
        }
        link.listener=reply;link.names=new ArrayList<>(labels);
        link.planning=plan?question:null;
        try{
            link.write(plan?"plan":"ask",new JSONObject().put("images",link.attach(frames)).put("question",question).put("labels",new JSONArray(labels)).put("follow",follow));
            link.waitForAnswer(link.seq,SystemClock.elapsedRealtime()+88000);
        }catch(Exception e){link.close(false);}
    }
    static void advise(String goal,Callback reply){advise(goal,false,reply);}
    static void advise(String goal,boolean web,Callback reply){
        if(!canAdvise()||!GoalInput.allowed(goal)){reply.done(null,"Geen voorstel beschikbaar.");return;}
        ModelLink c=current;
        if(c.listener!=null||c.step!=null||c.picture!=null||c.note!=null){reply.done(null,"Er loopt al een vraag.");return;}
        c.listener=reply;c.advising=true;c.planning=null;
        try{
            JSONObject req=new JSONObject().put("goal",goal);
            if(web)req.put("publicQueries",true);
            c.write("advice",req);
            c.waitForAnswer(c.seq,SystemClock.elapsedRealtime()+35000);
        }catch(Exception e){c.close(false);}
    }
    private void waitForAnswer(int id,long deadline){
        waitForAnswer(id,deadline,false);
    }
    private void waitForAnswer(int id,long deadline,boolean routing){
        if(listener==null || closed || seq!=id)return;
        try{
            if(!valid()||SystemClock.elapsedRealtime()>=deadline){close(true);return;}
            JSONObject obj=received();
            String kind=obj==null?"":obj.optString("kind");
            if((advising?"advice":"answer").equals(kind)||"error".equals(kind)||routing&&"advice".equals(kind)){
                String answer=obj.getString("answer");
                if(!Assistant.clean(answer,1000))throw new IOException();
                LinkFrame.Result result=null;
                if("advice".equals(kind)){
                    JSONArray items=obj.getJSONArray("apps");
                    if(items.length()>3||!(obj.get("vision") instanceof Boolean))throw new IOException();
                    List<String> labels=new ArrayList<>();
                    for(int i=0;i<items.length();i++){
                        if(!(items.get(i) instanceof String))throw new IOException();
                        labels.add(items.getString(i));
                    }
                    result=new LinkFrame.Result(answer,labels,obj.getBoolean("vision"));
                    if(obj.has("publicQueries")){
                        JSONArray terms=obj.getJSONArray("publicQueries");
                        if(terms.length()>3||!labels.isEmpty()||obj.getBoolean("vision"))throw new IOException();
                        List<String> proposed=new ArrayList<>();
                        for(int i=0;i<terms.length();i++){
                            if(!(terms.get(i) instanceof String))throw new IOException();
                            proposed.add(terms.getString(i));
                        }
                        result.publicQueries=Collections.unmodifiableList(proposed);
                    }
                }else if("answer".equals(kind)){
                    if(id==historySeq)testLog=obj.optInt("testlog")==1;
                    if(planning==null){
                        result=new LinkFrame.Result(answer,obj.optString("action"),obj.optInt("index"),names);
                        result.rows=DialogSize.rows(obj.optInt("rows"));
                        result.font=DialogSize.font(obj.optInt("font"));
                    }
                    else result=new LinkFrame.Result(answer,Goal.checked(planning,obj.optString("app"),obj.optString("action"),obj.optString("value")));
                }
                planning=null;advising=false;
                discardImages();Callback notify=listener;listener=null;names=Collections.emptyList();
                notify.done(result,result==null?answer:null);
            }else replyWake.schedule(()->waitForAnswer(id,deadline,routing),190);
        }catch(Exception e){close(true);}
    }
    static void photo(String topic,List<String> skip,Photo listener){
        photo(topic,skip,null,listener);
    }
    static void photo(String topic,List<String> skip,String thread,Photo listener){
        if(!photos()){listener.done(null,"Koppel opnieuw via Termux → AI → l.");return;}
        ModelLink c=current;
        if(c.listener!=null||c.step!=null||c.picture!=null||c.note!=null){listener.done(null,"Er loopt al een vraag.");return;}
        c.picture=listener;
        try{
            c.discardImages();
            c.write("photo",new JSONObject().put("topic",topic).put("skip",new JSONArray(skip)).put("thread",thread));
            c.waitPhoto(c.seq,SystemClock.elapsedRealtime()+82000);
        }catch(Exception e){c.close(true);}
    }
    private void waitPhoto(int id,long end){
        if(closed||seq!=id||picture==null)return;
        try{
            if(!valid()||SystemClock.elapsedRealtime()>end)throw new IOException();
            JSONObject o=received();
            if(o==null||"busy".equals(o.optString("kind"))){
                replyWake.schedule(()->waitPhoto(id,end),110);return;
            }
            String answer=o.getString("answer");
            if(!Assistant.clean(answer,350))throw new IOException();
            PhotoCard card=null;
            if("photo".equals(o.getString("kind"))){
                int n=o.getInt("length");
                if(n<4||n>MediaPlan.MAX_BYTES)throw new IOException();
                byte[] bytes=new byte[n];
                try{
                    if(Os.pread(file.getFileDescriptor(),bytes,0,n,MediaPlan.OFFSET+3*MediaPlan.MAX_BYTES)!=n)throw new IOException();
                    card=new PhotoCard(o,bytes);
                }finally{Arrays.fill(bytes,(byte)0);}
            }else if(!"error".equals(o.getString("kind")))throw new IOException();
            discardImages();Arrays.fill(frame,(byte)0);
            Photo cb=picture;picture=null;
            cb.done(card,card==null?answer:null);
        }catch(Exception e){close(true);}
    }
    static void decide(JSONObject payload,Frames image,String run,int tick,Step callback){
        if(!live()){callback.done(null,"Koppel opnieuw via Termux → AI → l.");return;}
        ModelLink c=current;
        if(c.listener!=null||c.step!=null||c.picture!=null||c.note!=null){callback.done(null,"Rond de andere vraag eerst af.");return;}
        c.step=callback;
        try{
            c.write("step",payload.put("images",c.attach(image)).put("run",run).put("tick",tick));
            c.readStep(c.seq,run,tick,SystemClock.elapsedRealtime()+38000,0);
        }catch(Exception e){c.close(true);}
    }
    private void readStep(int id,String run,int tick,long deadline,int probe){
        if(step==null||closed||id!=seq)return;
        try{
            if(!valid()||SystemClock.elapsedRealtime()>deadline)throw new IOException();
            JSONObject o=received();
            if(o==null||"busy".equals(o.optString("kind"))){
                int delay=probe==0?4:probe==1?8:probe==2?18:probe==3?36:85;
                replyWake.schedule(()->readStep(id,run,tick,deadline,probe+1),delay);return;
            }
            String message=o.getString("answer");
            int max="decision".equals(o.optString("kind"))?Live.Decision.messageLimit(o.optString("action")):650;
            if(!Assistant.clean(message,max))throw new IOException();
            Live.Decision d=null;
            if("decision".equals(o.getString("kind"))){
                if(!run.equals(o.getString("run"))||o.getInt("tick")!=tick)throw new IOException();
                for(String f:new String[]{"index","x","y"})if(!(o.get(f) instanceof Integer))throw new IOException();
                d=new Live.Decision(o.getString("action"),o.getInt("index"),o.getInt("x"),o.getInt("y"),o.getString("value"),message,o.optBoolean("local",false));
                d.browse=o.optBoolean("browse",false);
                if(o.has("verified")){
                    if(!Boolean.TRUE.equals(o.get("verified"))||!Boolean.TRUE.equals(o.get("local"))||
                       !(o.get("markerIndex") instanceof Integer))throw new IOException();
                    d.verified=true;d.markerIndex=o.getInt("markerIndex");
                }else if(o.has("markerIndex"))throw new IOException();
                d.reason=o.optString("reason","");
                if(!d.reason.matches("|route|beeld|keuze|veiligheid|toegang|herstel|verbinding|controle|laden|limiet"))throw new IOException();
                d.pages=o.optInt("pages",0);
                if(d.pages<0||d.pages>48)throw new IOException();
                d.reached=o.optInt("reached",0);d.total=o.optInt("total",0);
                if(d.reached<0||d.reached>d.total||d.total>6)throw new IOException();
            }else if(!"error".equals(o.optString("kind")))throw new IOException();
            Step cb=step;step=null;discardImages();Arrays.fill(frame,(byte)0);
            cb.done(d,d==null?message:null);
        }catch(Exception e){close(true);}
    }
    static void abortPending(){
        ++connecting;
        ModelLink c=current;
        if(c!=null)c.cancelStartup=true;
        if(c!=null&&(c.step!=null||c.listener!=null||c.picture!=null||c.note!=null))stop();
    }
    static void stop(){stop("",0);}
    private final RunSignals trail=new RunSignals();
    static void signal(long ms,int app,int event){
        ModelLink c=current;
        if(c!=null&&c.ready&&!c.closed)c.trail.add(ms,app,event);
    }
    // One byte in the private link: presence and a bounded renewal counter.
    // No text, keypresses, model input, or approval is sent by this hint.
    static final int TEXT_HINT=30722;
    private Object textOwner;
    private int hintCounter;
    private long hintedAt;
    // Keep only an existing empty preparation alive while Android resolves
    // a typed task. This cannot start a server, turn, control or app.
    private Runnable handoff;
    private void cancelHandoff(){
        if(handoff!=null){ui.removeCallbacks(handoff);handoff=null;}
    }
    static void typingToTask(Object owner){
        ModelLink c=current;
        if(c==null||owner==null||c.textOwner!=owner)return;
        if(!c.ready||c.closed||!c.free()||!c.valid()||c.phaseCode!=0||c.handoff!=null){
            c.clearTextHint();return;
        }
        c.handoff=c::clearTextHint;
        if(!ui.postDelayed(c.handoff,1500))c.clearTextHint();
    }
    static void textHint(Object owner,boolean present){
        ModelLink c=current;
        if(c==null||!c.ready||c.closed||owner==null)return;
        if(!present){
            if(c.textOwner==owner)c.clearTextHint();
            return;
        }
        if(!c.free()||!c.valid()||c.phaseCode==5)return;
        c.cancelHandoff();
        long now=SystemClock.elapsedRealtime();
        if(c.textOwner==owner&&now-c.hintedAt<15000)return;
        int next=c.hintCounter%255+1;
        try{
            if(Os.pwrite(c.file.getFileDescriptor(),new byte[]{(byte)next},0,1,TEXT_HINT)==1){
                c.textOwner=owner;c.hintCounter=next;c.hintedAt=now;
            }
        }catch(Exception ignored){}
    }
    private void clearTextHint(){
        cancelHandoff();
        if(textOwner==null)return;
        textOwner=null;
        try{Os.pwrite(file.getFileDescriptor(),new byte[]{0},0,1,TEXT_HINT);}
        catch(Exception ignored){}
    }
    private int phaseCode;
    static void phase(int code){
        ModelLink c=current;
        if(c==null||!c.ready||c.closed||code<0||code>5||c.phaseCode==code)return;
        try{
            if(Os.pwrite(c.file.getFileDescriptor(),new byte[]{(byte)code},0,1,30721)==1)c.phaseCode=code;
        }catch(Exception ignored){}
        // Publish the phase first. Termux can observe both writes together.
        if(c.handoff!=null)c.clearTextHint();
    }
    static void stop(String report,int count){
        measure(report,count,-1,0,0,null);
    }
    static void measure(String report,int count,long elapsed,int requests,int scans,long[] timing){
        ModelLink c=current;
        if(c==null || !c.ready)return;
        c.clearTextHint();c.longBody.clear();
        if(c.free()&&c.lease.redundantStop(report))return;
        c.discardImages();c.listener=null;c.step=null;c.picture=null;c.note=null;c.planning=null;c.advising=false;c.names=Collections.emptyList();c.replyWake.cancel();c.poll.removeCallbacksAndMessages(null);
        Arrays.fill(c.frame,(byte)0);
        try{
            JSONObject stop=new JSONObject().put("report",report).put("count",count);
            if(elapsed>=0&&timing!=null){
                JSONArray phases=new JSONArray();
                for(long value:timing)phases.put(value);
                stop.put("phases",phases).put("perf",new JSONArray().put(elapsed).put(requests).put(scans)
                    .put(timing[RunTiming.SCAN]).put(timing[RunTiming.IMAGE]).put(timing[RunTiming.DECISION]));
            }
            c.write("stop",stop);
            if(SystemClock.elapsedRealtime()>=c.until)c.close(false);
        }catch(Exception e){c.close(false);}
    }
    static void disconnect(){++connecting;if(current!=null)current.close(true);}
    private void close(boolean notify){
        if(closed)return;
        clearTextHint();
        if(notify)try{write("bye",new JSONObject());}catch(Exception ignored){}
        discardImages();closed=true;ready=false;approvals.forget();
        ui.removeCallbacks(change);
        if(current==this){current=null;ConnectionService.release();}
        replyWake.close();poll.removeCallbacksAndMessages(null);
        longBody.clear();Arrays.fill(frame,(byte)0);
        try{file.close();}catch(IOException ignored){}
        Callback cb=listener;listener=null;planning=null;advising=false;names=Collections.emptyList();
        Step callback=step;step=null;
        Photo photo=picture;picture=null;
        Note active=note;note=null;
        if(active!=null)active.finish(null,0,"De verbinding is verbroken. Koppel opnieuw in Termux.",false);
        if(photo!=null)photo.done(null,"Koppeling gesloten. Kies in Termux AI → l.");
        if(cb!=null)cb.done(null,"Koppeling gesloten. Kies in Termux AI → L.");
        if(callback!=null)callback.done(null,"Koppeling gesloten. Kies in Termux AI → l.");
        Bubble.signal();
    }
}
