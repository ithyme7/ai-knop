package nl.lokaal.aiknop;

import android.graphics.Rect;
import android.os.Bundle;
import android.view.accessibility.AccessibilityNodeInfo;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashSet;
import java.util.Objects;
import java.util.Set;
import java.util.regex.Pattern;
import org.json.JSONArray;

/** Read-only text on one shared window. Never a source of actions,
 * permissions, hidden fields, URLs or element identifiers. */
final class ScreenReadout {
    static final int CANDIDATES=64,ROWS=18,UNITS=768;
    private static final Pattern CURRENCY=Pattern.compile("\\p{Sc}");
    private static final class Span {
        final Rect box;
        final boolean heading,link;
        final String text;
        Span(Rect box,boolean heading,String text,boolean link){
            this.box=box;this.heading=heading;this.text=text;this.link=link;
        }
        public boolean equals(Object obj){
            if(!(obj instanceof Span))return false;
            Span s=(Span)obj;
            return link==s.link&&heading==s.heading&&box.left==s.box.left&&box.right==s.box.right&&
                box.top==s.box.top&&box.bottom==s.box.bottom&&text.equals(s.text);
        }
        public int hashCode(){return Objects.hash(box.top,box.left,box.bottom,box.right,heading,text,link);}
    }
    private final Set<Span> candidates=new HashSet<>();
    private final ArrayList<Span> shown=new ArrayList<>();
    private static final Comparator<Span> POSITION=Comparator
        .comparingInt((Span s)->s.box.top).thenComparingInt(s->s.box.left)
        .thenComparingInt(s->s.box.bottom).thenComparingInt(s->s.box.right)
        .thenComparing(s->s.text).thenComparing(s->s.heading);

    // Called only for an owned, visible, non-editable leaf after the normal
    // privacy checks. Don't copy descriptions, hints, URLs or unbounded text.
    void offer(AccessibilityNodeInfo node,CharSequence value,Rect box,Rect bounds,ScanText scan){
        offer(node,value,box,bounds,scan,false);
    }
    void offer(AccessibilityNodeInfo node,CharSequence value,Rect box,Rect bounds,ScanText scan,boolean inList){
        if(candidates.size()>=CANDIDATES||box==null||value==null||value.length()<1||value.length()>88||
           node.isCheckable()||node.isShowingHintText()||node.isScrollable()||
           box.top<bounds.top||box.left<bounds.left||box.right>bounds.right||box.bottom>bounds.bottom||
           box.left>=box.right||box.top>=box.bottom)return;
        Bundle extra=node.getExtras();
        if(extra!=null&&extra.getBoolean("AccessibilityNodeInfo.offscreen",false))return;
        String text=value.toString().trim();
        if(text.isEmpty()||!Assistant.clean(text,88))return;
        // A visible list title often is the link itself. Keep literal text
        // alongside its neighbouring values across reconnects. Never store
        // the option index, target, URL, accessibility description or action.
        boolean link=node.isClickable();
        if(link){
            CharSequence cls=node.getClassName();
            if(!inList||!("android.widget.TextView".equals(cls)||"android.view.View".equals(cls))||
               PhoneUI.playbackProgress(cls,text))return;
        }
        // A visible amount may be read verbatim. Ignore a currency symbol
        // only for labelling; it never creates a tappable control.
        if(!Live.canShare(text,scan)&&(!CURRENCY.matcher(text).find()||
            !Live.canShare(CURRENCY.matcher(text).replaceAll(" ").trim(),scan)))return;
        candidates.add(new Span(box,node.isHeading(),text,link));
    }
    // A different field may be visited after the text itself. Mask filtering
    // must finish only after the COMPLETE traversal on both sides.
    void seal(LiveScreen s){
        candidates.removeIf(row->!s.clearOfFields(row.box));
    }
    // Both traversals straddle acquisition of the same masked image. Do
    // not mix moving text or multiple frames into one apparent observation.
    void pair(ScreenReadout first){
        shown.clear();
        candidates.retainAll(first.candidates);
        if(candidates.isEmpty())return;
        ArrayList<Span> order=new ArrayList<>(candidates);
        order.sort(POSITION);
        int left=UNITS;
        // A control's child may also be the only title for the amount
        // below it. Options expire immediately; keep its verified wording.
        for(Span row:order){
            if(row.text.length()>left)continue;
            shown.add(row);
            left-=row.text.length();
            if(shown.size()==ROWS||left==0)break;
        }
    }
    boolean retained(ScreenReadout next){
        return shown.isEmpty()||next!=null&&next.candidates.containsAll(shown);
    }
    JSONArray payload(Rect bounds){
        if(shown.isEmpty())return null;
        JSONArray result=new JSONArray();
        boolean any=false;
        for(Span row:shown){
            Rect box=row.box;
            int l=PhoneUI.scale(box.left,bounds.left,bounds.width());
            int t=PhoneUI.scale(box.top,bounds.top,bounds.height());
            int r=PhoneUI.scale(box.right,bounds.left,bounds.width());
            int b=PhoneUI.scale(box.bottom,bounds.top,bounds.height());
            if(l>=r||t>=b)continue;
            result.put(new JSONArray().put(l).put(t).put(r).put(b).put(row.heading?1:0).put(row.text));
            any=true;
        }
        return any?result:null;
    }
}
