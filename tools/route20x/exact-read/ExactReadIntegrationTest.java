package nl.lokaal.aiknop;

import java.util.*;

/** Uses the actual extracted local-read methods of LiveAgent and LiveScreen.
 * Android node/window/scan transport are explicit synthetic fixtures. A
 * boundary counter represents an otherwise model-eligible scripted screen,
 * not a real inference call or a measured device task. */
final class ExactReadIntegrationTest {
    static int assertions;
    static void check(boolean ok,String message){assertions++;if(!ok)throw new AssertionError(message);}
    static final String GOAL="Lees op dit scherm de waarden bij ‘Versie’ en ‘Aantal’.";
    static final class SystemClock {
        static long time;
        static long uptimeMillis(){return time;}
    }
    static final class Rect {
        int left,top,right,bottom;
        Rect(int l,int t,int r,int b){left=l;top=t;right=r;bottom=b;}
        Rect(Rect other){this(other.left,other.top,other.right,other.bottom);}
        boolean contains(Rect b){return left<=b.left&&top<=b.top&&right>=b.right&&bottom>=b.bottom;}
        public boolean equals(Object other){
            if(!(other instanceof Rect))return false;
            Rect r=(Rect)other;return left==r.left&&top==r.top&&right==r.right&&bottom==r.bottom;
        }
        public int hashCode(){return Arrays.hashCode(new int[]{left,top,right,bottom});}
    }
    static final class AccessibilityNodeInfo {
        final int id;
        String text,desc="",hint="";
        String pkg="fixture.reader";
        int window=11,children;
        Rect box=new Rect(10,30,200,80);
        boolean visible=true,enabled=true,secret,editable,clickable,checkable,scrollable,showHint;
        boolean refreshOk=true,refreshThrows;
        String onRefresh;
        int cost;
        AccessibilityNodeInfo(int id,String text){this.id=id;this.text=text;}
        CharSequence getText(){return text;}
        CharSequence getContentDescription(){return desc;}
        CharSequence getHintText(){return hint;}
        boolean isVisibleToUser(){return visible;}
        boolean isEnabled(){return enabled;}
        boolean isEditable(){return editable;}
        boolean isClickable(){return clickable;}
        boolean isCheckable(){return checkable;}
        boolean isScrollable(){return scrollable;}
        boolean isShowingHintText(){return showHint;}
        int getChildCount(){return children;}
        boolean refresh(){
            SystemClock.time+=cost;
            if(refreshThrows)throw new IllegalStateException("fixture");
            if(onRefresh!=null)text=onRefresh;
            return refreshOk;
        }
        public boolean equals(Object other){return other instanceof AccessibilityNodeInfo&&id==((AccessibilityNodeInfo)other).id;}
        public int hashCode(){return id;}
    }
    // Same exact read methods as the production-source patch, with just the
    // Android types/window state replaced by stubs.
    static final class LiveScreen {
        int window=11,index=0,movement;
        String pkg="fixture.reader",scene="menu";
        Rect bounds=new Rect(0,0,500,700);
        final List<Rect> masks=new ArrayList<>();
        boolean web,drafting,editable,loading,loadingText,watch,demo;
        boolean foreign;
        boolean own(AccessibilityNodeInfo n){return n!=null&&window==n.window&&pkg.equals(n.pkg);}
        boolean secret(AccessibilityNodeInfo n){return n.secret;}
        Rect position(AccessibilityNodeInfo n){return n.box==null?null:new Rect(n.box);}
        boolean plainPage(){return !editable&&!watch&&!demo&&!loading;}
        boolean loadingCaption(){return loadingText;}
        String key(){return scene+"#"+movement;}
        // SCREEN_METHODS

        LiveScreen(ExactViewportRead.Request r){
            if(r!=null){exactRequest=r;exactFrame=new ExactViewportRead.Frame<>(r);exactEvents=0;}
        }
        void scan(AccessibilityNodeInfo... nodes){
            if(exactFrame==null)return;
            for(AccessibilityNodeInfo n:nodes){
                // Model the existing full-tree guard's decisions; production
                // traversal and actual node checks are separately wired.
                if(!n.visible)continue;
                if(!own(n)){exactFrame.invalidate();continue;}
                if(n.editable){editable=true;exactFrame.invalidate();continue;}
                if(n.secret||Live.privateText(n.text)||Live.privateText(n.desc)||Live.privateText(n.hint)){
                    exactFrame.invalidate();continue;
                }
                exactText(n,position(n));
            }
            if(foreign)exactFrame.invalidate();
            verifyExact();
        }
    }
    static final int LIVE=1;
    static final class Controls {
        int mode=LIVE,targetId=11;
        String targetPackage="fixture.reader";
        boolean stop=true;
        boolean stopReady(){return stop;}
    }
    interface Callback {void done(LiveScreen s,String error);}
    static final class Agent {
        ExactViewportRead.Request exactRead;
        int exactWindow=11;
        boolean exactTried;
        Live.Run run=new Live.Run(GOAL,false,false,0,true);
        Object prior,fast;
        boolean spoken,hasShared,permission=true;
        Phone.Entry[] apps={new Phone.Entry("Reader","Reader","fixture.reader","Reader")};
        int index=0,contentEvents;
        final Controls c=new Controls();
        int inspectionCalls,normalBoundaries,localFinishes,windowChecks,eventOnWindowCheck;
        String checkedFact="",answer;
        Callback pending;
        Agent(boolean enabled){exactRead=enabled?ExactViewportRead.parse(GOAL):null;}
        boolean active(){return run!=null;}
        boolean routeScope(){return permission&&active()&&!run.watch;}
        boolean valid(Live.Run owner,int tag){return run==owner&&owner.valid(tag,0)&&c.stopReady();}
        boolean sameWindow(LiveScreen screen){
            if(++windowChecks==eventOnWindowCheck)contentEvents++;
            return screen!=null&&screen.window==c.targetId&&c.targetPackage.equals(screen.pkg)&&screen.index==index;
        }
        void inspect(Callback cb){inspectionCalls++;check(pending==null,"multiple local rechecks");pending=cb;}
        void observe(){normalBoundaries++;}
        void finish(String message,boolean ok){
            check(ok&&valid(run,run.tag()),"completion after STOP");
            check(!checkedFact.isEmpty(),"no independent proof footer");
            answer=message;localFinishes++;
        }
        // AGENT_METHODS

        void initial(LiveScreen screen){if(!exactLocal(screen))normalBoundaries++;}
        void deliver(LiveScreen second){
            check(pending!=null,"missing local recheck");
            Callback cb=pending;pending=null;cb.done(second,null);
        }
        void stop(){
            run.stop();run=null;dropExactRead();c.stop=false;
        }
        void pause(){run.pause();dropExactRead();}
    }

    static LiveScreen screen(Agent a,int version,int count,int change){
        LiveScreen s=new LiveScreen(a.exactRead);
        AccessibilityNodeInfo v=new AccessibilityNodeInfo(1,"Versie: 10."+version);
        AccessibilityNodeInfo n=new AccessibilityNodeInfo(2,"Aantal: "+count);
        n.box=new Rect(10,90,200,160);
        AccessibilityNodeInfo other=new AccessibilityNodeInfo(3,"Niet gevraagde tekst");
        switch(change){
            case 0:break;
            case 1:n.text="Aantal";break;
            case 2:n.clickable=true;break;
            case 3:n.visible=false;break;
            case 4:n.enabled=false;break;
            case 5:n.box=new Rect(10,600,200,850);break;
            case 6:n.desc="Aantal: 111";break;
            case 7:n.hint="Aantal";break;
            case 8:n.showHint=true;break;
            case 9:n.children=1;break;
            case 10:n.checkable=true;break;
            case 11:n.editable=true;break;
            case 12:n.scrollable=true;break;
            case 13:s.web=true;break;
            case 14:s.loading=true;break;
            case 15:s.loadingText=true;break;
            case 16:s.masks.add(new Rect(0,0,10,10));break;
            case 17:s.foreign=true;break;
            case 18:n.pkg="fixture.other";break;
            case 19:n.window=99;break;
            case 20:n.secret=true;break;
            case 21:n.onRefresh="Aantal: 999";break;
            case 22:n.refreshThrows=true;break;
            case 23:n.refreshOk=false;break;
            case 24:n.cost=201;break;
            case 25:s.drafting=true;break;
            case 26:s.watch=true;break;
            case 27:other.text="Aantal: "+count;break;
            case 28:other.text="Aantal: "+count+" ongeldige tekst";break;
            case 29:other.desc="Aantal: "+count;break;
            case 30:other.text="Aantal";break;
            case 31:n.onRefresh="Aantal: wachtwoord";break;
            case 32:n=new AccessibilityNodeInfo(90,n.text);n.box=new Rect(10,90,200,160);break;
            case 33:n.box=new Rect(10,100,200,170);break;
            case 34:s.scene="andere knoppen";break;
            case 35:s.movement=1;break;
            case 36:s.bounds=new Rect(0,0,550,700);break;
            default:throw new AssertionError();
        }
        s.scan(other,n,v);
        return s;
    }

    static int controlCases(){
        int cases=0;
        for(int variation=1;variation<=31;variation++){
            Agent a=new Agent(true);
            a.initial(screen(a,6,42,variation));
            check(a.localFinishes==0&&a.normalBoundaries==1&&a.inspectionCalls==0,"bad first read "+variation);
            cases++;
        }
        for(int variation=1;variation<=36;variation++){
            Agent a=new Agent(true);
            a.initial(screen(a,6,42,0));
            check(a.inspectionCalls==1&&a.localFinishes==0,"missing independent scan");
            a.deliver(screen(a,6,42,variation));
            check(a.localFinishes==0&&a.normalBoundaries==1,"bad second read "+variation);cases++;
        }
        for(int variation=0;variation<12;variation++){
            Agent a=new Agent(true);
            a.initial(screen(a,6,42,0));
            LiveScreen second=screen(a,6,42,0);
            switch(variation){
                case 0:a.contentEvents++;break;
                case 1:second.exactEvents=1;break;
                case 2:a.c.targetId=19;break;
                case 3:a.permission=false;break;
                case 4:a.prior=new Object();break;
                case 5:a.hasShared=true;break;
                case 6:a.spoken=true;break;
                case 7:a.apps=new Phone.Entry[]{a.apps[0],new Phone.Entry("Other","Other","fixture.other","Other")};break;
                case 8:a.c.mode=2;break;
                case 9:a.fast=new Object();break;
                case 10:a.run.begin(a.run.tag(),0);break;
                case 11:a.dropExactRead();break;
                default:throw new AssertionError();
            }
            a.deliver(second);
            check(a.localFinishes==0&&a.normalBoundaries==1,"scope/event changed "+variation);cases++;
        }
        for(int variation=0;variation<3;variation++){
            Agent a=new Agent(true);a.initial(screen(a,6,42,0));
            LiveScreen second=screen(a,6,42,0);
            if(variation==0)a.stop();
            if(variation==1)a.pause();
            if(variation==2)a.c.stop=false;
            a.deliver(second);
            check(a.localFinishes==0&&a.normalBoundaries==0,"STOP/pause leaked action");cases++;
        }
        Agent a=new Agent(true);LiveScreen first=screen(a,6,42,0);
        a.contentEvents++;a.initial(first);
        check(a.localFinishes==0&&a.normalBoundaries==1&&a.inspectionCalls==0,"event during first scan");cases++;
        a=new Agent(true);a.initial(screen(a,6,42,0));a.deliver(null);
        check(a.localFinishes==0&&a.normalBoundaries==1,"missing second frame");cases++;
        a=new Agent(true);a.initial(screen(a,6,42,0));a.deliver(screen(a,6,43,0));
        check(a.localFinishes==0&&a.normalBoundaries==1,"changed value");cases++;
        a=new Agent(true);a.initial(screen(a,6,42,0));a.deliver(screen(a,7,42,0));
        check(a.localFinishes==0&&a.normalBoundaries==1,"second label changed");cases++;
        a=new Agent(true);first=screen(a,6,42,0);first.window=99;a.initial(first);
        check(a.localFinishes==0&&a.normalBoundaries==1&&a.inspectionCalls==0,"stale first window");cases++;
        a=new Agent(true);a.initial(screen(a,6,42,0));a.eventOnWindowCheck=3;
        a.deliver(screen(a,6,42,0));
        check(a.localFinishes==0&&a.normalBoundaries==1,"event at final window check");cases++;
        return cases;
    }

    public static void main(String[] args){
        int controls=controlCases(),baseline=0,local=0,fallback=0,positive=0;
        // Exact same synthetic controls and goal, independent proof per
        // frame. Original 10.6 classifiers were checked separately.
        for(int i=1;i<=200;i++){
            Agent b=new Agent(false),c=new Agent(true);
            b.initial(screen(b,i,2*i,0));baseline+=b.normalBoundaries;
            c.initial(screen(c,i,2*i,0));c.deliver(screen(c,i,2*i,0));
            check(c.localFinishes==1&&c.normalBoundaries==0&&c.inspectionCalls==1,"stable exact read did not finish");
            String expected="Android geeft op dit scherm door: Versie: 10."+i+"; Aantal: "+2*i+".";
            check(expected.equals(c.answer),"incorrect final answer");
            check(c.exactRead==null,"local read state survived");
            positive++;local+=c.localFinishes;fallback+=c.normalBoundaries;
        }
        System.out.println("{\"measurement\":\"scripted_extracted_local_read_boundary\",\"device_runs\":0,\"actual_model_calls\":0"+
            ",\"positive_cases\":"+positive+",\"baseline_scripted_boundaries\":"+baseline+
            ",\"candidate_scripted_boundaries\":"+fallback+",\"candidate_local_proofs\":"+local+
            ",\"fault_control_cases\":"+controls+",\"assertions\":"+assertions+"}");
    }
}
