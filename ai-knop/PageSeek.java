package nl.lokaal.aiknop;

import android.graphics.Rect;
import android.os.*;
import android.view.accessibility.AccessibilityEvent;
import android.view.accessibility.AccessibilityNodeInfo;
import static android.view.accessibility.AccessibilityNodeInfo.AccessibilityAction;

/** Exact find on the currently approved page. During the existing complete
 * traversal only compare the one requested literal. No directory of other
 * text, off-screen options, pixels, gestures or coordinates goes to a model.
 * An off-screen match is never proof and can never be clicked. */
final class PageSeek {
    /** Read after a short quiet interval, bounded even during animation.
     * No event, including a late event, can carry a target or an action. */
    static final class Pacer {
        private final Handler ui=new Handler(Looper.getMainLooper());
        private Runnable pending;
        private String pkg;
        private int window;
        private long since,limit,due;
        private int notices;
        void clear(){
            if(pending!=null)ui.removeCallbacks(pending);
            pending=null;pkg=null;
        }
        void arm(int window,String pkg,long sent,Runnable read){
            clear();
            this.pkg=pkg;this.window=window;since=sent;notices=0;
            long now=SystemClock.uptimeMillis();limit=now+340;due=now+205;
            pending=new Runnable(){
                public void run(){
                    if(this!=pending)return;
                    pending=null;Pacer.this.pkg=null;
                    read.run();
                }
            };
            ui.postDelayed(pending,205);
        }
        void event(AccessibilityEvent e){
            if(pending==null||e.getEventType()!=AccessibilityEvent.TYPE_VIEW_SCROLLED||
               e.getWindowId()!=window||e.getPackageName()==null||!pkg.contentEquals(e.getPackageName())||
               e.getEventTime()<since)return;
            // Smooth scrolling often reports two or three positions
            // approximately 100 ms apart. Avoid scanning in the middle
            // of the first frame and invalidating the entire traversal.
            long now=SystemClock.uptimeMillis();
            int delta=e.getScrollDeltaY();
            boolean early=now-since<40&&delta!=0&&delta!=-1&&delta!=Integer.MIN_VALUE;
            // The first notice from an animated list can itself take
            // 130-190 ms. A second notice often describes the final
            // position. Read soon after that one, instead of always
            // assuming a third. The worker must still prove motion.
            int gap;
            if(++notices==1)gap=early?44:now-since>=90?155:118;
            else gap=notices>=3||delta==-1||now-since>=200?32:88;
            long wake=Math.min(limit,now+gap);
            if(now>=limit||wake==due)return;
            ui.removeCallbacks(pending);due=wake;ui.postDelayed(pending,wake-now);
        }
    }
    final Live.ScrollGoal goal;
    private final String pkg;
    private final int window;
    private AccessibilityNodeInfo visible,outside,viewport;
    private boolean duplicate,editing,matched;
    private int scrolls;
    PageSeek(Live.ScrollGoal goal,String pkg,int window){
        this.goal=goal;this.pkg=pkg;this.window=window;
    }
    private boolean owns(AccessibilityNodeInfo n){
        return n!=null&&n.getWindowId()==window&&n.getPackageName()!=null&&pkg.contentEquals(n.getPackageName());
    }
    private boolean right(CharSequence t){
        return t!=null&&t.length()<=60&&goal.label.equalsIgnoreCase(t.toString().trim());
    }
    private boolean matches(AccessibilityNodeInfo n){
        if(!owns(n)||!n.isEnabled()||n.isEditable()||n.isCheckable()||LiveScreen.secret(n))return false;
        CharSequence t=n.getText(),d=n.getContentDescription();
        return right(t)&&(d==null||d.length()==0||right(d))||
            (t==null||t.length()==0)&&right(d);
    }
    // Generic FORWARD and BACKWARD occur on carousels too. Do not infer
    // direction from the size, label, order or package of a control.
    static final int VERTICAL=1,HORIZONTAL=2,AMBIGUOUS=3;
    static int axis(AccessibilityNodeInfo node){
        return axis(node,node.getActionList());
    }
    private static int axis(AccessibilityNodeInfo node,java.util.List<AccessibilityAction> a){
        String role=String.valueOf(node.getClassName());
        boolean side="android.widget.HorizontalScrollView".equals(role)||
            a.contains(AccessibilityAction.ACTION_SCROLL_LEFT)||a.contains(AccessibilityAction.ACTION_SCROLL_RIGHT)||
            a.contains(AccessibilityAction.ACTION_PAGE_LEFT)||a.contains(AccessibilityAction.ACTION_PAGE_RIGHT);
        boolean vertical=a.contains(AccessibilityAction.ACTION_SCROLL_UP)||a.contains(AccessibilityAction.ACTION_SCROLL_DOWN)||
            a.contains(AccessibilityAction.ACTION_PAGE_UP)||a.contains(AccessibilityAction.ACTION_PAGE_DOWN);
        if(side)return vertical?AMBIGUOUS:HORIZONTAL;
        if(!vertical&&(role.endsWith("ViewPager")||role.endsWith("ViewPager2")))return AMBIGUOUS;
        // A regular list or web page can advertise just FORWARD/BACKWARD.
        return VERTICAL;
    }
    void visit(AccessibilityNodeInfo n,boolean shown){
        if(shown&&n.isScrollable()){
            int direction=axis(n);
            if(direction==VERTICAL){scrolls++;viewport=n;}
            else if(direction==AMBIGUOUS)scrolls+=2;
        }
        if(n.isEditable()){if(shown&&n.isFocused())editing=true;return;}
        if(!matches(n))return;
        matched=true;
        if(shown){
            if(visible!=null&&!n.equals(visible))duplicate=true;
            visible=n;
        }else if(n.getActionList().contains(AccessibilityAction.ACTION_SHOW_ON_SCREEN)){
            if(outside!=null&&!n.equals(outside))duplicate=true;
            outside=n;
        }
    }
    private boolean ok(LiveScreen s){
        return !s.demo&&!s.watch&&!editing&&!s.loading()&&!s.loadingCaption()&&!duplicate&&
            window==s.window&&pkg.equals(s.pkg);
    }
    // Web content may first expose only the top pixels of the target
    // line. Do not mark the title reached while its centre is clipped by
    // the trailing edge of the scrollable region. This is only allowed
    // to continue inside the same verified ancestor in the given direction.
    boolean clipped(LiveScreen s){
        if(visible==null||viewport==null||scrolls!=1||!ok(s)||!s.canScroll(goal.heading()))return false;
        Rect r=new Rect(),box=new Rect();
        visible.getBoundsInScreen(r);viewport.getBoundsInScreen(box);
        if(r.isEmpty()||box.isEmpty()||r.centerX()<box.left||r.centerX()>=box.right)return false;
        int inset=Math.max(2,(box.bottom-box.top)/14);
        boolean edge=!goal.upward()?r.centerY()>=box.bottom-inset:r.centerY()<=box.top+inset;
        return edge&&descendant(visible,viewport);
    }
    boolean found(LiveScreen s){
        AccessibilityNodeInfo n=visible;
        if(n==null||!ok(s)||!n.refresh()||!n.isVisibleToUser()||!matches(n))return false;
        Rect r=new Rect();n.getBoundsInScreen(r);
        if(r.isEmpty()||!s.bounds.contains(r.centerX(),r.centerY())||clipped(s))return false;
        if(!goal.button)return true;
        for(LiveScreen.Hit h:s.hits){
            if(h.origin!=null&&h.origin.equals(n)&&goal.label.equalsIgnoreCase(h.option.label)&&
               ("nav".equals(h.option.type)||"named".equals(h.option.type)||"review".equals(h.option.type))&&
               s.duplicates(h)==1&&s.fresh(h))return true;
        }
        return false;
    }
    int direction(LiveScreen s){
        if(!ok(s)||scrolls!=1||visible!=null&&!clipped(s))return 0;
        int idx=0;
        for(int i=0;i<s.hits.size();i++)if(goal.allows(s.hits.get(i).option)){
            if(idx!=0)return 0;
            idx=i+1;
        }
        return idx;
    }
    /** A literal without a stated direction may be behind the user. For
     * an index-backed list, inspect the earlier section only if we began
     * in the middle and Android confirmed arriving at the lower edge.
     * This choice is scoped to the current run. It never flips twice. */
    boolean orient(LiveScreen s,ScrollPath path,LiveScreen.Hit last){
        if(!goal.shortForm||goal.upward()||!ok(s)||visible!=null||scrolls!=1)return false;
        LiveScreen.Hit up=null;
        for(LiveScreen.Hit h:s.hits){
            if("scroll".equals(h.option.type)&&"Omhoog".equals(h.option.label)){
                if(up!=null)return false;
                up=h;
            }
        }
        boolean down=s.canScroll("Omlaag");
        if(last==null){
            goal.startedInside=up!=null&&down;
            if(up==null)return false;
            if(down&&(outside==null||!belowOrAbove(outside,up,false)||!descendant(outside,up.control)))return false;
        }else{
            if(!goal.startedInside||up==null||down||!ScrollPath.sameSurface(last,up)||
               !path.movedIn(s))return false;
        }
        goal.turnUp();
        return true;
    }
    private boolean belowOrAbove(AccessibilityNodeInfo n,LiveScreen.Hit container){
        return belowOrAbove(n,container,!goal.upward());
    }
    private boolean belowOrAbove(AccessibilityNodeInfo n,LiveScreen.Hit container,boolean down){
        Rect r=new Rect();n.getBoundsInScreen(r);
        Rect b=container.box;
        if(b==null||r.centerX()<b.left||r.centerX()>=b.right)return false;
        if(!r.isEmpty())return down?r.top>=b.bottom:r.bottom<=b.top;
        // Android's View clips the leading and trailing edges
        // independently. Far outside a ScrollView this inverts top and
        // bottom. Only accept that exact boundary, a declared reveal
        // action, and a distinct off-screen child of our verified list.
        if(r.top>r.bottom&&r.left<r.right&&!n.isVisibleToUser()){
            return down?r.top>b.bottom&&Math.abs((long)r.bottom-b.bottom)<=2L:
                    r.bottom<b.top&&Math.abs((long)r.top-b.top)<=2L;
        }
        // A web provider can flatten every off-screen row to the nearest
        // edge, leaving only a zero-height line. Original extents can
        // establish direction, never visibility, a tap or a coordinate.
        if(r.top!=r.bottom||r.left>=r.right||
           Math.abs((long)r.top-(down?b.bottom:b.top))>2L)return false;
        try{
            Bundle e=n.getExtras();
            if(e==null||!n.isVisibleToUser()&&!e.getBoolean("AccessibilityNodeInfo.offscreen",false))return false;
            int top=e.getInt("AccessibilityNodeInfo.unclippedTop",Integer.MIN_VALUE);
            int bottom=e.getInt("AccessibilityNodeInfo.unclippedBottom",Integer.MIN_VALUE);
            int height=e.getInt("AccessibilityNodeInfo.unclippedHeight",0);
            if(top==Integer.MIN_VALUE||bottom==Integer.MIN_VALUE||height<=0||
               (long)bottom-top!=height)return false;
            int left=e.getInt("AccessibilityNodeInfo.unclippedLeft",Integer.MIN_VALUE);
            int right=e.getInt("AccessibilityNodeInfo.unclippedRight",Integer.MIN_VALUE);
            return left!=Integer.MIN_VALUE&&left<=r.left&&right>=r.right&&
                 (down?top>=b.bottom:bottom<=b.top);
        }catch(RuntimeException malformed){return false;}
    }
    private boolean descendant(AccessibilityNodeInfo n,AccessibilityNodeInfo parent){
        for(int left=24;left>0;left--){
            n=n.getParent();
            if(n==null||!owns(n)||LiveScreen.secret(n)||n.isEditable())return false;
            if(n.equals(parent))return n.isVisibleToUser()&&n.isScrollable()&&axis(n)==VERTICAL;
            if(n.isScrollable())return false;
        }
        return false;
    }
    // Numeric diagnosis only in the synthetic scrolling fixture. No
    // labels, positions, package names or provider data leave this view.
    int probe(LiveScreen s){
        int bits=matched?1:0;
        if(visible!=null)bits|=2;
        if(duplicate)bits|=4;
        if(outside==null)return bits;
        bits|=8;
        if(outside.isVisibleToUser())bits|=16;
        int idx=direction(s);
        if(idx<=0)return bits;
        LiveScreen.Hit h=s.hits.get(idx-1);
        Rect b=h.box,r=new Rect();outside.getBoundsInScreen(r);
        if(r.isEmpty())bits|=32;
        if(r.top>r.bottom)bits|=16384;
        if(Math.abs((long)r.bottom-b.bottom)<=2L)bits|=32768;
        if(r.top==r.bottom)bits|=64;
        if(Math.abs((long)r.top-b.bottom)<=2)bits|=128;
        if(r.left<r.right)bits|=256;
        if(descendant(outside,h.control))bits|=512;
        Bundle e=outside.getExtras();
        if(e!=null){
            if(e.getBoolean("AccessibilityNodeInfo.offscreen",false))bits|=8192;
            if(e.getInt("AccessibilityNodeInfo.unclippedHeight",0)>0)bits|=1024;
            if(e.getInt("AccessibilityNodeInfo.unclippedTop",Integer.MIN_VALUE)>=b.bottom)bits|=2048;
        }
        if(belowOrAbove(outside,h))bits|=4096;
        return bits;
    }
    boolean candidate(LiveScreen s){
        int i=direction(s);
        return i>0&&outside!=null&&belowOrAbove(outside,s.hits.get(i-1));
    }
    /** Called only after two scans with the same window and control. */
    AccessibilityNodeInfo jump(PageSeek prior,LiveScreen.Hit container){
        AccessibilityNodeInfo n=outside;
        if(n==null||prior==null||!n.equals(prior.outside)||prior.duplicate||duplicate||
           !goal.allows(container.option)||!n.refresh()||!matches(n)||
           !n.getActionList().contains(AccessibilityAction.ACTION_SHOW_ON_SCREEN)||
           !belowOrAbove(n,container)||!descendant(n,container.control))return null;
        return n;
    }
    // Prefer a whole vertical page only when the very same scrollable
    // element explicitly advertises it. Never synthesize coordinates.
    static int action(LiveScreen.Hit h,boolean whole){
        if(h==null||h.control==null||!"scroll".equals(h.option.type)||!h.control.isScrollable()||
                !h.control.isEnabled()||!h.control.isVisibleToUser())return 0;
        boolean down=h.action==AccessibilityNodeInfo.ACTION_SCROLL_FORWARD;
        if(!down&&h.action!=AccessibilityNodeInfo.ACTION_SCROLL_BACKWARD)return 0;
        if(!(down?"Omlaag":"Omhoog").equals(h.option.label))return 0;
        java.util.List<AccessibilityAction> options=h.control.getActionList();
        if(axis(h.control,options)!=VERTICAL||!options.contains(down?AccessibilityAction.ACTION_SCROLL_FORWARD:AccessibilityAction.ACTION_SCROLL_BACKWARD))return 0;
        AccessibilityAction page=down?AccessibilityAction.ACTION_PAGE_DOWN:AccessibilityAction.ACTION_PAGE_UP;
        if(whole&&options.contains(page))return page.getId();
        return h.action;
    }
    static boolean show(AccessibilityNodeInfo n){
        return n.performAction(AccessibilityAction.ACTION_SHOW_ON_SCREEN.getId());
    }
}
