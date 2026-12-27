package nl.lokaal.aiknop;
import android.app.SearchManager;
import android.content.*;
import android.content.pm.*;
import android.graphics.Rect;
import android.net.Uri;
import android.os.*;
import android.text.InputType;
import android.view.accessibility.AccessibilityNodeInfo;
import java.util.*;
import java.util.concurrent.*;
import org.json.*;
import static android.view.accessibility.AccessibilityNodeInfo.*;

/** A bounded, short-lived view of one user-approved window. Node references
 * are never serialized and are never reused for a different observation. */
final class LiveScreen {
    static final ExecutorService worker=Executors.newSingleThreadExecutor();
    static final Handler ui=new Handler(Looper.getMainLooper());
    interface Callback {void done(LiveScreen s,String failure);}
    static final class Hit {
        final Live.Choice option;final AccessibilityNodeInfo control;final Rect box;
        final int app,action,kind,region;
        final AccessibilityNodeInfo origin;
        final String field,caption,description,sourceText,sourceDescription;
        final boolean multiline,resultButton;
        Hit(String type,String name,AccessibilityNodeInfo control,Rect box,int app,int action){
            this(type,name,control,box,app,action,control,false);
        }
        Hit(String type,String name,AccessibilityNodeInfo control,Rect box,int app,int action,AccessibilityNodeInfo origin,boolean task){
            this(type,name,control,box,app,action,origin,task,0);
        }
        Hit(String type,String name,AccessibilityNodeInfo control,Rect box,int app,int action,AccessibilityNodeInfo origin,boolean task,int region){
            this.origin=origin;this.region=region;
            kind=("named".equals(type)||"review".equals(type))&&control!=null?
                PhoneUI.contentKind(control,origin,name,task):0;
            resultButton=action==ACTION_CLICK&&((task&&"review".equals(type))||"named".equals(type))&&
                PhoneUI.resultButton(control,origin,name);
            this.app=app;this.control=control;this.box=box;this.action=action;
            field="write".equals(type)?EditorTarget.hints(control):"";
            multiline="write".equals(type)&&EditorTarget.multiline(control);
            caption=control!=null&&action==ACTION_CLICK?textOf(control.getText()):"";
            description=control!=null&&action==ACTION_CLICK?textOf(control.getContentDescription()):"";
            sourceText=origin!=null&&origin!=control?textOf(origin.getText()):caption;
            sourceDescription=origin!=null&&origin!=control?textOf(origin.getContentDescription()):description;
            option=new Live.Choice(type,name,app+"|"+action+"|"+name+"|"+(box==null?"":box.flattenToString()));
        }
        boolean same(Hit other){
            return other!=null&&option.same(other.option)&&sameTarget(other);
        }
        boolean sameTarget(Hit other){
            return other!=null&&app==other.app&&action==other.action&&region==other.region&&option.label.equals(other.option.label)&&
                option.type.equals(other.option.type)&&multiline==other.multiline&&field.equals(other.field)&&Objects.equals(control,other.control)
                &&sourceText.equals(other.sourceText)&&sourceDescription.equals(other.sourceDescription)
                &&resultButton==other.resultButton&&kind==other.kind&&Objects.equals(origin,other.origin)&&caption.equals(other.caption)&&description.equals(other.description);
        }
        private static String textOf(CharSequence s){return s==null?"":s.toString();}
        boolean captionMatches(AccessibilityNodeInfo node){
            return action!=ACTION_CLICK||caption.equals(textOf(node.getText()))&&description.equals(textOf(node.getContentDescription()));
        }
    }
    final ArrayList<Hit> hits=new ArrayList<>();
    final ArrayList<Live.Choice> options=new ArrayList<>();
    final List<Rect> masks=new ArrayList<>();
    final int index,window;
    final String pkg;
    final Rect bounds;
    final boolean vision,watch,demo,drafting,titleRequested;
    final LiveFast.Evidence evidence;
    final PageSeek page;
    final boolean reading;
    int surfaces,horizontalSurfaces;
    private long readLayout;
    boolean canScroll(String label){
        for(Hit h:hits)if("scroll".equals(h.option.type)&&label.equals(h.option.label))return true;
        return false;
    }
    boolean oneList(){
        return reading&&vision&&!demo&&!watch&&pageBarrier()==0;
    }
    // A diagnostic only, never permission to act. 0 requires a single
    // stable vertical list. No label, node, or coordinate leaves Android.
    int pageBarrier(){
        if(loading()||loadingCaption())return 2;
        if(surfaces>1)return 1;
        return surfaces==1&&(canScroll("Omlaag")||canScroll("Omhoog"))?0:3;
    }
    int pageLane(ScrollPath path,String last,int tick){
        return tick>1&&"Scroll omlaag".equals(last)&&path.movedIn(this)&&path.contiguous(false)?2:1;
    }
    void readPayload(JSONObject payload,ScrollPath path,Live.Coverage coverage,boolean afterWait)throws JSONException{
        boolean moved=path.movedIn(this)&&path.contiguous(true);
        boolean edge=afterWait&&!loading()&&!loadingCaption()&&!canScroll("Omlaag");
        if(surfaces==1&&!loading()&&!loadingCaption())
            coverage.view(canScroll("Omhoog"),canScroll("Omlaag"),moved,edge);
        else coverage.view(false,false,false,false);
        payload.put("pageRead",true).put("surface",Math.min(surfaces,2))
               .put("movement",moved).put("edge",edge);
        if(loadingCaption())payload.put("loading",true);
    }
    private AccessibilityNodeInfo focusedSearch,passiveField;
    private int focusedCount;
    AccessibilityNodeInfo submittedField(){
        return focusedCount==1&&evidence.state()==LiveFast.Evidence.FIELD?focusedSearch:null;
    }
    private final LiveTargets targets;
    final Set<String> seenTargets=new LinkedHashSet<>();
    private final HashSet<String> seen=new HashSet<>();
    private boolean editable,loader,loadingText,approved;
    private boolean lookaheadContent;
    private static final Set<String> LOOKAHEAD_MENU=new HashSet<>(Arrays.asList(
        "Menu","Meer opties","Overzicht","Bibliotheek","Collecties","Ontdekken","Verkennen",
        "Help","Informatie","Info","Overview","Explore","Library","Bekijk alles","Meer",
        "Kaart","Home","Zoeken","Zoek","Search","Eén scherm terug"));
    private static boolean menuText(CharSequence text){
        if(text==null||text.length()==0)return true;
        if(text.length()>36)return false;
        String canonical=Live.standard(text.toString());
        return canonical!=null&&LOOKAHEAD_MENU.contains(canonical);
    }
    private AccessibilityNodeInfo namedNode;
    private boolean severalNamedNodes;
    // A matched title can be the very same button, or real content.
    // Only the former is redundant. Never infer identity from text alone.
    int namedButton(){
        if(vision||namedNode==null||severalNamedNodes||seenTargets.size()!=1||
           !headings.isEmpty()||!namedNode.isClickable()||namedNode.isHeading()||
           namedNode.getChildCount()!=0||namedNode.isCheckable())return 0;
        String label=seenTargets.iterator().next();
        int match=0;
        for(int i=0;i<hits.size();i++){
            Hit h=hits.get(i);
            if(!label.equalsIgnoreCase(h.option.label))continue;
            if(match!=0||!"nav".equals(h.option.type)||h.action!=ACTION_CLICK||
               !namedNode.equals(h.control)||!namedNode.equals(h.origin)||duplicates(h)!=1)return 0;
            match=i+1;
        }
        return match;
    }
    boolean lookaheadMenu(){
        return plainPage()&&!loadingCaption()&&!lookaheadContent&&!web&&surfaces==0&&horizontalSurfaces==0
            &&ambiguous.isEmpty()&&repeatedNames.isEmpty()&&(seenTargets.isEmpty()||namedButton()>0)&&hits.size()<20;
    }

    private static final java.util.regex.Pattern SPINNER=java.util.regex.Pattern.compile(
        "(?iu)\\s*(?:(?:bezig met laden|even geduld|aan het laden|wordt geladen|please wait)(?:\\s*\\.{1,3}|…)?|(?:laden|loading)\\s*(?:\\.{2,3}|…))\\s*");
    private static boolean placeholder(CharSequence value){
        return value!=null&&value.length()<=36&&SPINNER.matcher(value).matches();
    }
    boolean loading(){return loader;}
    boolean loadingCaption(){return loadingText;}
    boolean canGoBack(){return !editable&&!watch&&!demo;}
    private final Map<String,AccessibilityNodeInfo> controls=new HashMap<>();
    private final Set<String> ambiguous=new HashSet<>();
    private final Set<String> headings=new TreeSet<>();
    // Only exact, individually requested titles. Keep the rendered node,
    // never a global map of arbitrary text or a result from another frame.
    private final Map<String,AccessibilityNodeInfo> literalNodes=new HashMap<>();
    private final Set<String> repeatedNames=new HashSet<>();
    private void literal(AccessibilityNodeInfo n,CharSequence value){
        String name=targets.match(value);
        if(name==null)return;
        seenTargets.add(name);
        if(!vision){
            if(namedNode==null)namedNode=n;
            else if(!namedNode.equals(n))severalNamedNodes=true;
        }
        if(approved){
            // A WebView may expose both a link and its one passive text
            // child under the same title. Treat just this parent/child pair
            // as one. Siblings, ambiguous titles and mixed actions stay out.
            AccessibilityNodeInfo old=literalNodes.put(name,n);
            if(old!=null&&!old.equals(n)){
                if(alias(old,n,name))literalNodes.put(name,old);
                else if(!alias(n,old,name))repeatedNames.add(name);
            }
        }
    }
    private boolean passiveHeading(AccessibilityNodeInfo parent,AccessibilityNodeInfo child,String name){
        if(!own(parent)||!parent.isHeading()||secret(parent)||parent.isEditable()||parent.isClickable()||
           parent.isCheckable()||!parent.isEnabled()||!parent.isVisibleToUser()||parent.getChildCount()!=1||
           !own(child)||child.isClickable()||child.isEditable()||child.isCheckable()||secret(child)||
           !child.isEnabled()||!child.isVisibleToUser()||!parent.equals(child.getParent())||!child.equals(parent.getChild(0))||
           !name.equals(targets.match(child.getText())))return false;
        Rect box=position(parent),r=position(child);
        if(box==null||r==null||!box.contains(r.centerX(),r.centerY()))return false;
        for(CharSequence t:new CharSequence[]{parent.getText(),parent.getContentDescription(),child.getContentDescription()})
            if(t!=null&&t.length()>0&&!name.equals(targets.match(t)))return false;
        return true;
    }
    private boolean alias(AccessibilityNodeInfo link,AccessibilityNodeInfo text,String name){
        if(link.isHeading()&&name.equals(targets.match(link.getText()))&&passiveHeading(link,text,name))return true;
        return link.isClickable()&&!text.isClickable()&&!text.isEditable()&&!text.isCheckable()&&
            link.getChildCount()==1&&link.equals(text.getParent())&&text.equals(link.getChild(0))&&
            position(link)!=null&&position(text)!=null&&
            PhoneUI.contentKind(link,text,name,true)!=0;
    }
    boolean duplicateLiteral(String name){return repeatedNames.contains(name);}
    boolean resultScope(){return approved&&vision&&plainPage()&&!loadingText;}
    int uniqueResult(String title){
        if(!resultScope()||!targets.includes(title)||repeatedNames.contains(title))return -1;
        AccessibilityNodeInfo node=literalNodes.get(title);
        if(node==null)return 0;
        int index=0;
        for(int i=0;i<hits.size();i++){
            Hit h=hits.get(i);
            if(!title.equalsIgnoreCase(h.option.label))continue;
            if(index!=0||!node.equals(h.origin)||!canBrowse(h,true)||h.box==null)return -1;
            index=i+1;
        }
        return index;
    }
    private Set<String> resultList(LiveScreen other){
        HashSet<String> rows=new HashSet<>();
        for(Hit h:hits){
            Live.Choice opt=h.option;
            // Other controls such as a persistent toolbar may coexist
            // with the rows, but must be identical and cannot move.
            if(!canBrowse(h,true)){
                boolean pinned=false;
                for(Hit b:other.hits)if(h.same(b)){pinned=true;break;}
                if(!pinned)return null;
            }
            if(!rows.add(opt.type+"#"+h.kind+"#"+opt.label))return null;
        }
        return rows;
    }
    boolean sameResultList(LiveScreen other){
        if(other==null||!resultScope()||!other.resultScope()||movement!=other.movement||
           window!=other.window||index!=other.index||!bounds.equals(other.bounds)||!pkg.equals(other.pkg)||
           !masks.equals(other.masks)||!seenTargets.equals(other.seenTargets)||!headings.equals(other.headings)||
           !ambiguous.isEmpty()||!other.ambiguous.isEmpty()||!repeatedNames.isEmpty()||!other.repeatedNames.isEmpty()||
           hits.size()!=other.hits.size()||hits.size()>=20||!controls.keySet().equals(other.controls.keySet()))return false;
        Set<String> a=resultList(other);
        return a!=null&&a.equals(other.resultList(this));
    }
    boolean resultHeading(String title){
        if(!resultScope()||!targets.includes(title)||repeatedNames.contains(title)||
           controls.containsKey(title.toLowerCase(Locale.ROOT)))return false;
        AccessibilityNodeInfo n=literalNodes.get(title);
        if(n==null||!n.refresh()||!own(n)||secret(n)||
           !n.isVisibleToUser()||!n.isEnabled()||n.isClickable()||n.isCheckable()||
           n.isEditable()||position(n)==null||!title.equals(targets.match(n.getText())))return false;
        if(!n.isHeading()){
            AccessibilityNodeInfo heading=n.getParent();
            return heading!=null&&heading.refresh()&&passiveHeading(heading,n,title);
        }
        CharSequence d=n.getContentDescription();
        return d==null||d.length()==0||title.equals(targets.match(d));
    }
    private int searchBoxes;
    boolean plainPage(){return !editable&&!watch&&!demo&&!loading();}
    boolean heading(String label){return headings.contains(label);}
    // Capture ambiguity before the options cap, including nodes outside
    // the 20 buttons offered to the model. Aliases of the same node are one.
    private void track(String name,AccessibilityNodeInfo button){
        String key=name.toLowerCase(Locale.ROOT);
        AccessibilityNodeInfo old=controls.put(key,button);
        if(old!=null&&!old.equals(button))ambiguous.add(key);
    }
    int navigation(String label){
        if(ambiguous.contains(label.toLowerCase(Locale.ROOT)))return -1;
        int choice=0;
        for(int i=0;i<hits.size();i++){
            Hit h=hits.get(i);
            if(!h.option.label.equalsIgnoreCase(label))continue;
            if(choice!=0||!"nav".equals(h.option.type)||h.control==null||h.control!=h.origin||
                (!label.equalsIgnoreCase(h.caption.trim())&&!label.equalsIgnoreCase(h.description.trim())))return -1;
            choice=i+1;
        }
        return choice;
    }
    private String scene;
    int movement;
    long observationRevision;
    private LiveScreen(int idx,String packageName,int windowId,Rect b,Live.Run task,boolean lab,String query,boolean draftHere){
        evidence=new LiveFast.Evidence(query);
        targets=task.targets;
        reading=task.reading&&!lab;
        lookaheadContent=lab||!task.task||task.watch||reading;
        page=task.scroll==null||lab?null:new PageSeek(task.scroll,packageName,windowId);
        drafting=draftHere&&!task.watch&&!lab&&TextCommand.draftHere(task.goal,packageName);
        titleRequested=drafting&&task.goal.matches("(?iu).*\\b(?:titel|title)\\b.*");
        index=idx;pkg=packageName;window=windowId;bounds=b;vision=task.vision;watch=task.watch;demo=lab;
    }
    static final String PROTECTED_VIEW="Android markeert een gevoelig veld of onderdeel. Live is gestopt.";
    private static final String FOREIGN="Een onderdeel hoort bij een andere app of een ander venster. Live is gestopt.";
    private static final String MASK="Ik kan een invoerveld niet afschermen. Live is gestopt.";
    private static final String HINT="Een beschrijving of invulhint wijst op privégegevens. Live is gestopt.";
    private static final String TEXT="Zichtbare tekst wijst op privégegevens. Live is gestopt.";
    static int privacyIssue(String message){
        if(PROTECTED_VIEW.equals(message))return RunSignals.VIEW_SECRET;
        if(FOREIGN.equals(message))return RunSignals.VIEW_FOREIGN;
        if(MASK.equals(message))return RunSignals.VIEW_MASK;
        if(HINT.equals(message))return RunSignals.VIEW_HINT;
        return TEXT.equals(message)?RunSignals.VIEW_TEXT:0;
    }
    // Only a previously approved task can request this bounded recheck.
    // The trial and Live share the same gate. A positive result is a delay
    // in ms, zero means two clean scans, a negative result ends recovery.
    static final class Recheck {
        private static final int[] DELAYS={120,280,560,920};
        private final long end=SystemClock.elapsedRealtime()+2600;
        private int round;
        private String key;
        private ArrayList<Rect> masks;
        static Recheck afterReturn(){
            Recheck gate=new Recheck();
            gate.round=1;
            return gate;
        }
        boolean expired(){return SystemClock.elapsedRealtime()>=end;}
        int rejected(String error){
            int reason=privacyIssue(error);
            boolean transientView=reason==RunSignals.VIEW_FOREIGN||reason==RunSignals.VIEW_MASK||
                reason==RunSignals.VIEW_HINT||reason==RunSignals.VIEW_TEXT;
            if(expired()||round>=DELAYS.length||!transientView&&(round==0||issue(error)==0))return -1;
            key=null;masks=null;
            return DELAYS[round++];
        }
        int clean(LiveScreen s){
            if(expired()||s==null||round==0)return -1;
            if(s.key().equals(key)&&s.masks.equals(masks))return 0;
            if(key!=null&&++round>DELAYS.length)return -1;
            key=s.key();masks=new ArrayList<>(s.masks);return 75;
        }
    }
    static final String PARTIAL="Deze pagina is nog niet volledig geladen. Live is gestopt.";
    static final String UNAVAILABLE="Dit venster is niet beschikbaar. Live is gestopt.";
    static Future<?> inspect(Controls c,Phone.Entry[] apps,int index,Live.Run run,boolean demo,String query,boolean draftHere,boolean granted,int misses,Callback cb){
        return inspect(c,apps,index,run,demo,query,draftHere,granted,misses,false,cb);
    }
    static Future<?> inspect(Controls c,Phone.Entry[] apps,int index,Live.Run run,boolean demo,String query,boolean draftHere,boolean granted,int misses,boolean pinned,Callback cb){
        AccessibilityNodeInfo root=c.window(!pinned,apps[index].pkg,true);
        if(root==null){ui.post(()->cb.done(null,null));return null;}
        LiveScreen scan=new LiveScreen(index,c.targetPackage,c.targetId,new Rect(c.targetBounds),run,demo,query,draftHere);
        scan.approved=granted&&run.vision&&!demo&&!run.watch;
        if(scan.approved&&run.task&&!scan.drafting&&!scan.reading&&DirectAccess.ordinary(apps[index]))
            scan.readout=new ScreenReadout();
        return worker.submit(()->{
            try{
                if(misses>0||pinned){
                    if(Build.VERSION.SDK_INT>=33)try{c.clearCachedSubtree(root);}catch(RuntimeException ignored){}
                    if(!root.refresh())throw new Incomplete(MISSING);
                }
                scan.collect(root);
                if(Thread.currentThread().isInterrupted())return;
                scan.addGeneral(c,apps);
                if(Thread.currentThread().isInterrupted())return;
                ui.post(()->cb.done(scan,null));
            }catch(Sensitive e){String reason=e.reason;ui.post(()->cb.done(null,reason));}
            catch(Incomplete e){ui.post(()->cb.done(null,e.reason));}
            catch(IllegalStateException e){ui.post(()->cb.done(null,PARTIAL));}
            catch(RuntimeException e){ui.post(()->cb.done(null,UNAVAILABLE));}
        });
    }
    static final String MISSING="De app levert nog geen volledige pagina.";
    static final String LIMIT="De pagina is te groot om volledig te controleren.";
    static final String TIMEOUT="De controle van de volledige pagina duurde te lang.";
    static int issue(String message){
        if(MISSING.equals(message))return RunSignals.PART_NULL;
        if(LIMIT.equals(message))return RunSignals.PART_SIZE;
        if(TIMEOUT.equals(message))return RunSignals.PART_TIME;
        if(PARTIAL.equals(message))return RunSignals.PART_CHANGED;
        return UNAVAILABLE.equals(message)?RunSignals.PART_API:0;
    }
    private static final class Incomplete extends RuntimeException {
        final String reason;
        Incomplete(String reason){this.reason=reason;}
    }
    private static final class Sensitive extends RuntimeException {
        final String reason;
        Sensitive(String reason){this.reason=reason;}
    }
    private boolean web;
    // Some web accessibility trees appear as soon as the document is
    // created. On a new, directly requested result, allow the renderer
    // to attach before the final scan. This cannot repeat ACTION_CLICK.
    int resultPreview(Hit h,int usual,long elapsed){
        if(!web||h==null||h.control==null||h.kind==0||h.action!=ACTION_CLICK||
           elapsed<0||elapsed>=280||!resultScope())return usual;
        return Math.max(usual,280-(int)elapsed);
    }
    private boolean own(AccessibilityNodeInfo n){
        return n!=null&&n.getWindowId()==window&&n.getPackageName()!=null&&pkg.contentEquals(n.getPackageName());
    }
    static boolean secret(AccessibilityNodeInfo n){
        if(n.isPassword()||Build.VERSION.SDK_INT>=34&&n.isAccessibilityDataSensitive())return true;
        if(!n.isEditable())return false;
        int t=n.getInputType(),v=t&InputType.TYPE_MASK_VARIATION,kind=t&InputType.TYPE_MASK_CLASS;
        return kind==InputType.TYPE_CLASS_TEXT&&(v==InputType.TYPE_TEXT_VARIATION_PASSWORD||
               v==InputType.TYPE_TEXT_VARIATION_WEB_PASSWORD||v==InputType.TYPE_TEXT_VARIATION_VISIBLE_PASSWORD)
            ||kind==InputType.TYPE_CLASS_NUMBER&&v==InputType.TYPE_NUMBER_VARIATION_PASSWORD;
    }
    private Rect position(AccessibilityNodeInfo n){
        Rect r=new Rect();n.getBoundsInScreen(r);
        return r.isEmpty()||!bounds.contains(r.centerX(),r.centerY())?null:r;
    }
    static boolean emptySearch(AccessibilityNodeInfo n){
        if(!n.isEditable()||!n.isEnabled()||!n.isVisibleToUser()||secret(n)||
          (n.getInputType()&InputType.TYPE_TEXT_FLAG_MULTI_LINE)!=0||
          !n.getActionList().contains(AccessibilityAction.ACTION_SET_TEXT))return false;
        if(!n.isShowingHintText()&&n.getText()!=null&&n.getText().length()>0)return false;
        return PhoneUI.searchField(n);
    }
    private void add(Hit h){
        if("named".equals(h.option.type)&&!targets.includes(h.option.label))return;
        if(h.action==ACTION_CLICK&&h.control!=null){
            for(Hit b:hits)if(h.control.equals(b.control)&&h.option.label.equalsIgnoreCase(b.option.label))return;
        }
        if(hits.size()>=Live.MAX_OPTIONS||!h.option.allowed(watch,vision)||!seen.add(h.option.type+h.option.identity))return;
        hits.add(h);options.add(h.option);
    }
    // Retain a requested text child of a clickable row even when the
    // visual review list is full. Preserve the existing review type and
    // every ownership, approval and duplicate check. Never stop walking.
    private static final int WEB=1,LIST=2,TOOLBAR=3,OUTSIDE=4;
    // Inherit one structural region during the bounded breadth-first scan.
    // No ancestor IPC, raw class, view ID or package is needed by the model.
    private static int region(int parent,CharSequence cls){
        if("android.webkit.WebView".equals(cls))return WEB;
        if(parent==TOOLBAR||"android.widget.Toolbar".equals(cls)||
           "androidx.appcompat.widget.Toolbar".equals(cls))return TOOLBAR;
        if(parent==WEB)return WEB;
        if("android.widget.ListView".equals(cls)||"android.widget.GridView".equals(cls)||
           "android.widget.ScrollView".equals(cls)||"androidx.recyclerview.widget.RecyclerView".equals(cls))
            return LIST;
        return parent;
    }
    private int priority(String name,int area){
        if(targets.match(name)!=null)return 3;
        if("Pictogram".equals(name))return 0;
        return area==WEB||area==LIST?2:1;
    }
    // Preserve order on ties. Even an off-catalogue duplicate still goes
    // through track() and the final duplicate and approval checks.
    private int lowest(ArrayList<Hit> rows,int below){
        int replace=-1;
        for(int i=rows.size()-1;i>=0&&below>0;i--){
            Hit h=rows.get(i);
            int score=priority(h.option.label,h.region);
            if(score<below){replace=i;below=score;}
        }
        return replace;
    }
    private void offerReview(ArrayList<Hit> rows,String name,AccessibilityNodeInfo button,Rect box,AccessibilityNodeInfo origin,int area){
        if(rows.size()>=20){
            if(!approved)return;
            for(Hit row:rows)if(name.equalsIgnoreCase(row.option.label))return;
            int replace=lowest(rows,priority(name,area));
            if(replace<0)return;
            rows.remove(replace);
        }
        rows.add(new Hit(watch?"mark":"review",name,button,box,index,ACTION_CLICK,origin,approved,area));
    }
    // Closed vocabulary. No arbitrary class names, IDs, field values,
    // paths or off-screen text are serialized.
    private static int role(Hit h){
        if(h.control==null)return 0;
        if(h.action==ACTION_SET_TEXT)return h.control.isFocused()?6:5;
        if(h.action!=ACTION_CLICK)return 0;
        if(h.kind!=0)return 4;
        if(!h.control.equals(h.origin))return 3;
        CharSequence cls=h.control.getClassName();
        if("android.widget.ImageButton".equals(cls))return 2;
        if("android.widget.Button".equals(cls))return 1;
        return 0;
    }
    private int nodes,visible,clickable;
    JSONArray profile(){
        return new JSONArray().put(nodes).put(visible).put(clickable).put(Math.min(8192,surfaces))
            .put(masks.size()).put(ambiguous.size()).put(web?1:0);
    }
    private void collect(AccessibilityNodeInfo root){
        ArrayDeque<AccessibilityNodeInfo> q=new ArrayDeque<>();q.add(root);
        ScanText words=new ScanText();
        // A browser may publish a large article as one flat list. Keep the
        // time and node limits even on pages with a malformed hierarchy.
        final int limit=8192;
        final byte[] regions=readout==null?null:new byte[limit];
        int queued=1;
        long end=SystemClock.uptimeMillis()+2400;
        ArrayList<Hit> later=new ArrayList<>();
        Hit search=null;
        Hit draft=null,focused=null;int draftCount=0,focusCount=0;
        AccessibilityNodeInfo scroll=null;long surface=0;int scrollRegion=0;
        int count=0;
        while(!q.isEmpty()){
            if(Thread.currentThread().isInterrupted())return;
            if(++count>limit)throw new Incomplete(LIMIT);
            if(SystemClock.uptimeMillis()>end)throw new Incomplete(TIMEOUT);
            AccessibilityNodeInfo n=q.removeFirst();
            if(!own(n)){
                if(vision&&n.isVisibleToUser())throw new Sensitive(FOREIGN);
                continue;
            }
            int children=n.getChildCount();
            if(children>limit-count-q.size())throw new Incomplete(LIMIT);
            CharSequence cls=n.getClassName();
            int region=regions==null?0:region(regions[count-1],cls);
            for(int i=0;i<children;i++){
                if(Thread.currentThread().isInterrupted())return;
                if(SystemClock.uptimeMillis()>end)throw new Incomplete(TIMEOUT);
                AccessibilityNodeInfo child=n.getChild(i);
                if(child==null)throw new Incomplete(MISSING);
                if(regions!=null)regions[queued++]=(byte)region;
                q.add(child);
            }
            if(!n.isVisibleToUser()){
                if(page!=null)page.visit(n,false);
                continue;
            }
            Rect box=position(n);
            if(box!=null){visible++;if(n.isClickable())clickable++;}
            if(box!=null&&"android.webkit.WebView".equals(cls))web=true;
            if(page!=null)page.visit(n,box!=null);
            if(secret(n))throw new Sensitive(PROTECTED_VIEW);
            CharSequence descriptionText=n.getContentDescription();
            if(words.privateText(descriptionText)||words.privateText(n.getHintText()))throw new Sensitive(HINT);
            if(n.isEditable()){
                editable=true;
                if(!watch&&!demo&&box!=null&&n.isFocused()){
                    focusedCount++;
                    if(!n.isShowingHintText()&&PhoneUI.searchField(n))focusedSearch=n;
                }
                if(box!=null&&!n.isShowingHintText())evidence.see(n.getText(),true);
                // An address bar can remain in the tree on every page. An
                // unfocused field is a local identity check only. Never put
                // its value, ID, hint, description or hash in a payload.
                if(approved&&masks.isEmpty()&&box!=null&&n.isEnabled()&&!n.isFocused()&&
                   !n.isShowingHintText()&&n.getText()!=null&&n.getText().length()>0&&
                   n.getText().length()<=2048&&!words.privateText(n.getText()))passiveField=n;
                Rect mask=new Rect();n.getBoundsInScreen(mask);
                if(mask.isEmpty()&&vision)throw new Sensitive(MASK);
                masks.add(mask);
                if(!watch&&!demo&&box!=null&&emptySearch(n)){
                    searchBoxes++;
                    search=new Hit("input","Leeg zoekveld",n,box,index,ACTION_SET_TEXT);
                }else if(drafting&&box!=null&&EditorTarget.blank(n)){
                    String field=EditorTarget.hints(n);
                    if(field.matches("(?iu).*\\b(?:zoek|zoeken|search|filter|ontvanger|recipient)\\b.*"))continue;
                    if(field.matches("(?iu).*\\b(?:titel|title|onderwerp|subject)\\b.*")!=titleRequested)continue;
                    draft=new Hit("write","Leeg tekstveld",n,box,index,ACTION_SET_TEXT);draftCount++;
                    if(n.isFocused()){focused=draft;focusCount++;}
                }
                continue;
            }
            CharSequence nodeText=n.getText();
            if(words.privateText(nodeText))throw new Sensitive(TEXT);
            if(readout!=null&&children==0)readout.offer(n,nodeText,box,bounds,words,region==WEB||region==LIST);
            // Once ruled out, skip further menu classification. The full
            // privacy and content traversal always continues.
            if(!lookaheadContent&&box!=null&&(n.isCheckable()||!menuText(nodeText)||!menuText(descriptionText)))
                lookaheadContent=true;
            if(box!=null){
                // Local comparison only. A text replacement without a
                // scroll event must not reuse a completed observation.
                if(reading){
                    CharSequence text=nodeText,desc=descriptionText;
                    if(text!=null&&text.length()!=0||desc!=null&&desc.length()!=0){
                        readLayout=31*readLayout+(text==null?0:text.toString().hashCode());
                        readLayout=31*readLayout+(desc==null?0:desc.toString().hashCode());
                        readLayout=31*readLayout+box.top;
                        readLayout=31*readLayout+box.left;
                    }
                }
                if(!loadingText&&!demo&&!watch&&!n.isClickable()&&!n.isCheckable()){
                    loadingText=placeholder(nodeText)||placeholder(descriptionText);
                    loader=loader||loadingText||
                        "android.widget.ProgressBar".equals(cls)&&n.getRangeInfo()==null;
                }
                evidence.see(nodeText,false);
                evidence.see(descriptionText,false);
                if(!demo){literal(n,nodeText);literal(n,descriptionText);}
            }
            if(box==null||!n.isEnabled())continue;
            if(!watch&&!demo&&n.isScrollable()){
                int axis=PageSeek.axis(n);
                if(axis==PageSeek.HORIZONTAL)horizontalSurfaces++;
                else if(axis==PageSeek.AMBIGUOUS)surfaces+=2; // 2+ disables automatic continuation
                else{
                    surfaces++;
                    long size=(long)box.width()*box.height();
                    if(size>surface){surface=size;scroll=n;scrollRegion=region;}
                }
            }
            // The complete tree and the privacy masks are still checked.
            // No other control or field is an action in read-only mode.
            if(reading||n.isCheckable())continue;
            String name=words.label(nodeText),description=words.label(descriptionText);
            if(name.isEmpty()&&nodeText!=null&&nodeText.length()>0)continue;
            if(description.isEmpty()&&descriptionText!=null&&descriptionText.length()>0)continue;
            if(name.isEmpty())name=description;
            // A seek bar and its elapsed time are not action targets. A
            // running player updates these repeatedly while the playback
            // controls stay in the same position.
            if(PhoneUI.playbackProgress(cls,name))continue;
            if(name.isEmpty()){
                if(vision&&!demo&&!watch&&n.isClickable()&&n.getChildCount()==0&&
                    !n.isScrollable()&&later.size()<20&&!box.isEmpty())
                    later.add(new Hit("review","Pictogram",n,box,index,ACTION_CLICK,n,false,region));
                continue;
            }
            String approved=words.standard(name);
            if(!description.isEmpty()&&!description.equalsIgnoreCase(name))approved=null;
            AccessibilityNodeInfo button=n;
            for(int climb=0;climb<2&&button!=null&&!button.isClickable();climb++)button=button.getParent();
            if((button==null||!button.isClickable())&&approved!=null&&approved.equalsIgnoreCase(name)&&
               !n.isClickable()&&!n.isEditable()&&!n.isCheckable()&&n.isHeading())headings.add(approved);
            if(!own(button)||!button.isClickable()||!button.isEnabled()||!button.isVisibleToUser()||
                button.isEditable()||button.isCheckable()||secret(button))continue;
            boolean sameNode=button.equals(n);
            Rect b=sameNode?box:position(button);
            if(b==null||!b.contains(box.centerX(),box.centerY()))continue;
            if(!sameNode){
                CharSequence buttonDescription=button.getContentDescription(),buttonText=button.getText();
                String other=words.label(buttonDescription);
                if(buttonDescription!=null&&buttonDescription.length()>0&&
                   (other.isEmpty()||!name.equalsIgnoreCase(other)))continue;
                if(buttonText!=null&&buttonText.length()>0&&!name.equalsIgnoreCase(words.label(buttonText)))continue;
                if(button.getChildCount()>2)approved=null;
            }
            track(approved!=null?approved:name,button);
            String named=!demo&&sameNode&&
                (description.isEmpty()||description.equalsIgnoreCase(name))?targets.match(name):null;
            String compose=drafting&&sameNode&&(description.isEmpty()||description.equalsIgnoreCase(name))?TextCommand.compose(name):null;
            if(compose!=null&&hits.size()<20){
                add(new Hit("compose",compose,button,box,index,ACTION_CLICK));
            }else if(approved!=null&&hits.size()<20){
                add(new Hit(watch?"mark":"nav",approved,button,box,index,ACTION_CLICK,n,false,region));
            }else if(named!=null&&hits.size()<24){
                add(new Hit("named",named,button,box,index,ACTION_CLICK,n,this.approved,region));
            }else if(!demo&&vision){
                offerReview(later,name,button,box,n,region);
            }
        }
        nodes=count;
        if(readout!=null)readout.seal(this);
        if(reading){searchBoxes=focusCount=draftCount=0;if(surfaces!=1)scroll=null;}
        if(searchBoxes==1)add(search);
        if(focusCount==1)add(focused);else if(draftCount==1)add(draft);
        if(scroll!=null){
            List<AccessibilityAction> a=scroll.getActionList();
            Rect area=position(scroll);
            // Unknown or competing vertical surfaces stay unclassified.
            int zone=surfaces==1&&(scrollRegion==WEB||scrollRegion==LIST)?scrollRegion:0;
            if(a.contains(AccessibilityAction.ACTION_SCROLL_FORWARD))
                add(new Hit("scroll","Omlaag",scroll,area,index,ACTION_SCROLL_FORWARD,scroll,false,zone));
            if(a.contains(AccessibilityAction.ACTION_SCROLL_BACKWARD))
                add(new Hit("scroll","Omhoog",scroll,area,index,ACTION_SCROLL_BACKWARD,scroll,false,zone));
        }
        // Reserve space without changing the order of the retained rows.
        // This matters for requests referring to the first or last item.
        int room=26-hits.size();
        while(approved&&later.size()>room){
            int drop=lowest(later,3);
            if(drop<0)break;
            later.remove(drop);
        }
        for(Hit h:later)if(hits.size()<26)add(h);
    }
    static Intent searchIntent(String pkg,String value){
        if(pkg.equals("com.google.android.apps.maps"))return new Intent(Intent.ACTION_VIEW,Uri.parse("geo:0,0?q="+Uri.encode(value))).setPackage(pkg);
        return new Intent(BrowserSearch.action(pkg,Intent.ACTION_SEARCH)).setPackage(pkg).putExtra(SearchManager.QUERY,value);
    }
    static boolean searchable(Controls c,String pkg,String value){
        try{
            ResolveInfo r=c.getPackageManager().resolveActivity(searchIntent(pkg,value),PackageManager.MATCH_DEFAULT_ONLY);
            return r!=null&&r.activityInfo!=null&&r.activityInfo.exported&&pkg.equals(r.activityInfo.packageName);
        }catch(RuntimeException unavailable){return false;}
    }
    // An additional numbered option. It never replaces a model choice
    // and is rebuilt on both observation and dispatch validation.
    void offerResults(){
        if(!watch&&!demo&&vision&&!reading)
            add(new Hit("search",BrowserSearch.DIRECT,null,null,index,0));
    }
    JSONObject browserState()throws JSONException{
        return new JSONObject().put("webView",web).put("focused",focusedCount>0)
            .put("forward",canScroll("Omlaag")).put("backward",canScroll("Omhoog"))
            .put("query",evidence.state());
    }
    private void addGeneral(Controls c,Phone.Entry[] apps){
        // A progress bar next to a real page (audio, video, download) is
        // never sufficient to stall navigation. Only an otherwise empty
        // screen may be treated as an intermediate loading screen.
        if(loader&&(editable||!seenTargets.isEmpty()||evidence.state()>=LiveFast.Evidence.LABEL||
                !options.isEmpty()))loader=false;
        if(!watch&&!demo&&!reading){
            if(searchable(c,pkg,"voorbeeld")){
                add(new Hit("search","Zoeken in deze app",null,null,index,0));
            }
            for(int i=0;i<apps.length;i++)if(i!=index)
                add(new Hit("app",apps[i].label,null,null,i,0));
            if(!editable)add(new Hit("back","Eén scherm terug",null,null,index,0));
        }
        StringBuilder b=new StringBuilder(pkg).append('/').append(window).append('/').append(bounds.flattenToString());
        for(Hit h:hits){
            b.append('\n').append(h.option.type).append(':').append(h.option.identity);
            if(h.region!=0)b.append("/region/").append(h.region);
        }
        if(loader)b.append("/loading/");
        if(!reading&&surfaces>1)b.append("/multiple-scroll/");
        if(reading)b.append("/read/").append(surfaces).append(loadingCaption()).append("/").append(readLayout);
        if(!headings.isEmpty())b.append("/titles/").append(headings);
        scene=b.append("/proof/").append(evidence.state()).append('/').append(seenTargets).toString();
    }
    String key(){return scene+"#"+movement;}
    boolean sameLookaheadMenu(LiveScreen other,Live.Decision d){
        if(other==null||!lookaheadMenu()||!other.lookaheadMenu()||!key().equals(other.key())||
            !layoutOnly(other,d)||d.index<1||d.index>hits.size())return false;
        if(!seenTargets.isEmpty()&&(namedButton()!=d.index||other.namedButton()!=d.index))return false;
        // The extra menu landmark is checked again after the preview.
        if(d.markerIndex<1||d.markerIndex>hits.size()||d.markerIndex==d.index)return false;
        Hit marker=hits.get(d.markerIndex-1),nextMarker=other.hits.get(d.markerIndex-1);
        Hit h=hits.get(d.index-1),fresh=other.hits.get(d.index-1);
        return "nav".equals(marker.option.type)&&!marker.option.label.equals(h.option.label)&&
            marker.same(nextMarker)&&duplicates(marker)==1&&other.duplicates(nextMarker)==1&&
            h.same(fresh)&&duplicates(h)==1&&other.duplicates(fresh)==1&&other.fresh(nextMarker)&&other.fresh(fresh);
    }
    boolean stillPlayerControl(LiveScreen other,Live.Decision decision){
        if(other==null||watch||demo||!"choose".equals(decision.action)||decision.index<1||
           decision.index>hits.size()||decision.index>other.hits.size()||movement!=other.movement||
           window!=other.window||!pkg.equals(other.pkg)||!bounds.equals(other.bounds)||
           !masks.equals(other.masks)||!seenTargets.equals(other.seenTargets))return false;
        Hit h=hits.get(decision.index-1),now=other.hits.get(decision.index-1);
        return "nav".equals(h.option.type)&&Live.player(h.option.label)&&h.same(now)&&
            duplicates(h)==1&&other.duplicates(now)==1&&other.fresh(now);
    }
    // A layout settling by a few pixels is only grounds to look again.
    // Pin the original window and every control, including any off-index
    // ambiguity. This is never sufficient to dispatch an action by itself.
    boolean layoutOnly(LiveScreen other,Live.Decision decision){
        if(other==null||!decision.local||decision.browse||!"choose".equals(decision.action)||
           !decision.value.isEmpty()||!plainPage()||!other.plainPage()||other.vision!=vision||
           index!=other.index||window!=other.window||movement!=other.movement||
           !pkg.equals(other.pkg)||!bounds.equals(other.bounds)||!masks.equals(other.masks)||
           !seenTargets.equals(other.seenTargets)||!headings.equals(other.headings)||
           !ambiguous.equals(other.ambiguous)||evidence.state()!=other.evidence.state()||
           decision.index<1||decision.index>hits.size()||hits.size()!=other.hits.size())return false;
        Hit original=hits.get(decision.index-1);
        String label=original.option.label;
        if(!"nav".equals(original.option.type)||original.box==null||ReflexPath.label(label).isEmpty()||
           navigation(label)!=decision.index||other.navigation(label)!=decision.index)return false;
        for(int i=0;i<hits.size();i++){
            Hit first=hits.get(i),next=other.hits.get(i);
            if(!first.sameTarget(next))return false;
            Rect a=first.box,b=next.box;
            if(a==null||b==null){if(a!=b)return false;continue;}
            if(Math.abs(a.left-b.left)>8||Math.abs(a.top-b.top)>8||
               Math.abs(a.right-b.right)>8||Math.abs(a.bottom-b.bottom)>8||
               !a.contains(b.centerX(),b.centerY())||!b.contains(a.centerX(),a.centerY()))return false;
        }
        return true;
    }
    /** A reordered list can change indices while a fixed button stays put.
     * Bind only an identical, unambiguous node. No matching by position,
     * fuzzy text or changing list content. The caller still refreshes it. */
    int stableButtonIndex(LiveScreen other,Live.Decision d,String goal){
        if(other==null||watch||demo||!"choose".equals(d.action)||d.index<1||d.index>hits.size()||
           d.browse||!d.value.isEmpty()||window!=other.window||movement!=other.movement||
           index!=other.index||!pkg.equals(other.pkg)||!bounds.equals(other.bounds)||vision!=other.vision||
           !masks.equals(other.masks)||!seenTargets.equals(other.seenTargets)||editable||other.editable||
           evidence.state()!=other.evidence.state())return -1;
        Hit original=hits.get(d.index-1);
        String label=original.option.label;
        if(!"nav".equals(original.option.type)||original.control==null||original.box==null||
            duplicates(original)!=1||other.duplicates(original)!=1)return -1;
        if(!Live.player(label)){
            if(!label.matches("Menu|Meer opties|Zoeken|Zoek|Search|Bibliotheek|Collecties|Overzicht|Library|Overview|Help")||
               !goal.matches("(?iu)^(?:tik op|klik op|kies|open|ga naar) (?:de |het )?(?:knop |tabblad )?"+
                        java.util.regex.Pattern.quote(label)+"[.! ]*$"))return -1;
        }
        if(!label.equalsIgnoreCase(original.caption.trim())&&!label.equalsIgnoreCase(original.description.trim()))return -1;
        for(int i=0;i<other.hits.size();i++)if(original.same(other.hits.get(i)))return i+1;
        return -1;
    }
    // Only the compressed, masked frame seen by the planner. Never a bitmap,
    // a persistent ID or a fallback for checking the Android node itself.
    byte[] appearance;
    boolean rebound;
    private ScreenReadout readout;
    void pairText(LiveScreen first,Frames frame){
        if(readout!=null&&first.readout!=null&&aligned(frame)&&!loading()&&!loadingCaption())
            readout.pair(first.readout);
    }
    boolean retainedText(LiveScreen next){
        return readout==null||readout.retained(next.readout);
    }
    // LiveImage covers an extra 12 source pixels on each side. Never rely
    // on a 32-unit margin for a frame scaled down by more than a factor 2.
    boolean aligned(Frames frame){
        return masks.isEmpty()||frame!=null&&(long)frame.windowWidth*2>=bounds.width()&&
            (long)frame.windowHeight*2>=bounds.height();
    }
    boolean clearOfFields(Rect box){
        if(box==null||masks.size()>16)return false;
        for(Rect mask:masks)if((long)box.left<mask.right+32L&&(long)box.right>mask.left-32L&&
               (long)box.top<mask.bottom+32L&&(long)box.bottom>mask.top-32L)return false;
        return true;
    }
    boolean stableFields(LiveScreen other){
        if(editable!=other.editable||!masks.equals(other.masks))return false;
        if(!editable)return masks.isEmpty();
        AccessibilityNodeInfo a=passiveField,b=other.passiveField;
        return masks.size()==1&&a!=null&&b!=null&&a.equals(b)&&a.getInputType()==b.getInputType()&&
            Objects.equals(a.getClassName(),b.getClassName())&&Objects.equals(a.getText(),b.getText())&&
            Objects.equals(a.getHintText(),b.getHintText())&&Objects.equals(a.getContentDescription(),b.getContentDescription());
    }
    // Some views publish one extra control after the visual layout has
    // settled. Detect a pure insertion, including when it shifts indices.
    // No missing, moved, replaced, re-labelled or re-ordered old controls.
    int insertedControl(LiveScreen other,Live.Decision d){
        if(other==null||appearance==null||d.local||d.verified||!d.browse||!d.value.isEmpty()||
           !"choose".equals(d.action)||d.index<1||d.index>hits.size()||hits.size()+1!=other.hits.size()||
           !vision||!other.vision||demo||other.demo||watch||other.watch||reading||other.reading||
           loading()||other.loading()||loadingCaption()||other.loadingCaption()||!stableFields(other)||
           window!=other.window||movement!=other.movement||index!=other.index||web!=other.web||
           !pkg.equals(other.pkg)||!bounds.equals(other.bounds)||surfaces!=other.surfaces||
           horizontalSurfaces!=other.horizontalSurfaces||evidence.state()!=other.evidence.state()||
           !seenTargets.equals(other.seenTargets)||!headings.equals(other.headings)||
           !ambiguous.equals(other.ambiguous)||!repeatedNames.equals(other.repeatedNames))return -1;
        Hit target=hits.get(d.index-1);
        if(!canBrowse(target,true)||!clearOfFields(target.box)||target.control==null||target.origin==null||
           !retainedText(other))return -1;
        Rect reach=new Rect();target.control.getBoundsInScreen(reach);
        if(reach.isEmpty()||!clearOfFields(reach))return -1;
        int original=0,resolved=-1;
        boolean inserted=false;
        for(int i=0;i<other.hits.size();i++){
            Hit h=other.hits.get(i);
            if(original<hits.size()&&hits.get(original).same(h)){
                if(++original==d.index)resolved=i+1;
            }else{
                if(inserted||h.action!=ACTION_CLICK||!other.clearOfFields(h.box)||h.control==null||
                   !("nav".equals(h.option.type)||"review".equals(h.option.type))||
                   h.control.equals(target.control)||h.control.equals(target.origin)||
                   target.option.label.equalsIgnoreCase(h.option.label)||other.duplicates(h)!=1||
                   Rect.intersects(target.box,h.box))return -1;
                Rect parent=new Rect();
                h.control.getBoundsInScreen(parent);
                if(parent.isEmpty()||!other.clearOfFields(parent)||Rect.intersects(reach,parent))return -1;
                inserted=true;
            }
        }
        return inserted&&resolved>0&&original==hits.size()&&other.canBrowse(other.hits.get(resolved-1),true)
            ?resolved:-1;
    }
    String visualKey(int[] pixels){
        if(pixels==null)return key();
        StringBuilder b=new StringBuilder(key());
        for(int p:pixels)b.append((char)(((p>>12)&0xf00)|((p>>8)&0xf0)|((p>>4)&15)));
        return b.toString();
    }
    int duplicates(Hit a){
        if(a.action==ACTION_CLICK&&ambiguous.contains(a.option.label.toLowerCase(Locale.ROOT)))return 2;
        int n=0;
        for(Hit b:hits)if(a.option.type.equals(b.option.type)&&a.option.label.equals(b.option.label))n++;
        return n;
    }
    boolean canBrowse(Hit h,boolean task){
        return vision&&!watch&&!demo&&("review".equals(h.option.type)||"named".equals(h.option.type))&&
            (h.kind==PhoneUI.LIST||task&&h.kind==PhoneUI.PAGE)&&duplicates(h)==1;
    }
    boolean resultButton(Hit h){
        return h.resultButton&&plainPage()&&!loadingCaption()&&masks.isEmpty();
    }
    boolean stillContent(Hit h,boolean task){
        return canBrowse(h,task)&&h.kind==PhoneUI.contentKind(h.control,h.origin,h.option.label,task);
    }
    boolean fresh(Hit h){
        if(h.control==null)return true;
        AccessibilityNodeInfo n=h.control;
        if(!n.refresh()||!own(n)||secret(n)||!h.captionMatches(n)||!n.isEnabled()||!n.isVisibleToUser()||n.isCheckable())return false;
        Rect box=position(n);
        if(box==null||!box.contains(h.box.centerX(),h.box.centerY()))return false;
        if(h.origin!=null&&!n.equals(h.origin)){
            AccessibilityNodeInfo src=h.origin;
            if(!src.refresh()||!own(src)||secret(src)||!src.isVisibleToUser()||!src.isEnabled()||
                    src.isClickable()||src.isEditable()||src.isCheckable()||!h.box.equals(position(src))||
                    !h.sourceText.equals(Hit.textOf(src.getText()))||
                    !h.sourceDescription.equals(Hit.textOf(src.getContentDescription())))return false;
            AccessibilityNodeInfo parent=src.getParent();
            if(parent!=null&&!parent.equals(n)&&!parent.isClickable())parent=parent.getParent();
            if(!n.equals(parent))return false;
        }
        if("input".equals(h.option.type))return emptySearch(n);
        if("write".equals(h.option.type))return drafting&&EditorTarget.blank(n)&&h.field.equals(EditorTarget.hints(n))&&h.multiline==EditorTarget.multiline(n);
        if("named".equals(h.option.type)){
            String text=n.getText()==null?"":n.getText().toString().trim();
            String desc=n.getContentDescription()==null?"":n.getContentDescription().toString().trim();
            if(!text.isEmpty()&&!desc.isEmpty()&&!text.equalsIgnoreCase(desc))return false;
            if(!h.option.label.equals(targets.match(text.isEmpty()?desc:text)))return false;
        }
        return "scroll".equals(h.option.type)?n.isScrollable()&&PageSeek.axis(n)==PageSeek.VERTICAL:n.isClickable()&&!n.isEditable();
    }
    interface ReviewHint { boolean required(LiveScreen screen,Hit hit); }
    JSONObject payload(Live.Run run,Phone.Entry[] apps,String last)throws JSONException{
        return payload(run,apps,last,null);
    }
    JSONObject payload(Live.Run run,Phone.Entry[] apps,String last,ReviewHint hint)throws JSONException{
        String proof=evidence.describe();
        if(!proof.isEmpty()){
            if(last.length()>80)last=last.substring(0,79)+"…";
            last=last+" "+proof;
        }
        JSONArray names=new JSONArray(),opts=new JSONArray();
        for(Phone.Entry item:apps)names.put(item.label);
        for(Hit hit:hits){
            Live.Choice choice=hit.option;
            JSONObject item=new JSONObject().put("type",choice.type).put("label",choice.label);
            if(hit.multiline)item.put("multiline",true);
            boolean review=hint!=null&&run.task&&!demo&&!watch&&
                ("named".equals(choice.type)||"review".equals(choice.type))&&hint.required(this,hit);
            if(review)item.put("confirm",true);
            if(run.task&&!demo&&!watch){
                int kind=role(hit);
                if(kind!=0)item.put("role",kind);
            }
            if(vision&&!demo&&!watch&&hit.box!=null&&
                ("named".equals(choice.type)||"review".equals(choice.type)||"nav".equals(choice.type))){
                Rect b=hit.box;
                JSONArray pos=new JSONArray().put(PhoneUI.scale(b.left,bounds.left,bounds.width()))
                    .put(PhoneUI.scale(b.top,bounds.top,bounds.height()))
                    .put(PhoneUI.scale(b.right,bounds.left,bounds.width()))
                    .put(PhoneUI.scale(b.bottom,bounds.top,bounds.height()));
                item.put("rect",pos);
                if(hit.kind!=0&&!review&&duplicates(hit)==1)item.put("content",true);
            }
            opts.put(item);
        }
        JSONObject data=new JSONObject().put("goal",run.goal).put("apps",names).put("current",index)
             .put("mode",run.watch?"watch":"assist").put("vision",run.vision).put("last",last).put("options",opts);
        if(readout!=null&&approved&&run.task&&run.vision){
            JSONArray regions=new JSONArray();boolean known=false;
            for(Hit h:hits){
                int region=h.region;
                if(region==0&&web&&h.action==ACTION_CLICK&&
                   ("nav".equals(h.option.type)||"review".equals(h.option.type)||"named".equals(h.option.type)))
                    region=OUTSIDE;
                regions.put(region);
                known|=region!=0;
            }
            if(known)data.put("regions",regions);
            JSONArray text=readout.payload(bounds);
            if(text!=null)data.put("readout",text);
        }
        if(!demo&&!reading){
            JSONArray visible=new JSONArray();
            for(String label:seenTargets)visible.put(label);
            data.put("seen",visible);
            // Only standard, explicitly requested navigation titles. Keep
            // arbitrary screen content and the user's documents out of this field.
            if(run.task&&!watch&&apps.length==1&&!headings.isEmpty()&&plainPage()&&run.goal.length()<=12000){
                JSONArray titles=new JSONArray();int count=0;
                for(String label:headings){
                    if(!Live.canShare(label)||label.indexOf('\'')>=0||
                       !java.util.regex.Pattern.compile("(?iu)(?<![\\p{L}\\p{M}\\p{N}_])"+
                       java.util.regex.Pattern.quote(label)+"(?![\\p{L}\\p{M}\\p{N}_])").matcher(run.goal).find())continue;
                    titles.put(label);if(++count==7)break;
                }
                if(count>0)data.put("routeTitles",titles);
            }
        }
        return data;
    }
}
