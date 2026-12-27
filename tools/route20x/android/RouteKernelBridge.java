package nl.lokaal.aiknop;

import android.graphics.Rect;
import android.os.SystemClock;
import java.util.ArrayList;
import java.util.Collections;

/**
 * Opt-in integration seam for the pinned 10.6 Android source.
 * Do not enable until the actual UI owner supplies a verified scope resolver
 * and binds all calls to the existing permission/STOP/TaskLease gate.
 * This class has no way to acquire permissions or invoke Android actions.
 */
final class RouteKernelBridge {
    // Must include current app/profile/install-version provenance. The existing
    // package name alone is not sufficient (e.g. duplicated work profiles).
    interface ScopeProof {
        RouteKernel.Scope verify(Phone.Entry approved, LiveScreen actual);
    }
    // Must be a cheap, current, UI-owner lease check: routeScope, mode,
    // permission, task epoch and STOP, not a persisted boolean.
    interface Access { boolean allowed(); }
    // Only the existing LiveAgent final checked dispatch can supply this.
    // It must enforce run.reserve, clearTarget, sameWindow and STOP rules.
    interface CheckedAction { boolean perform(LiveScreen.Hit actual); }

    static final int OFF=0, TRAIN=1, REPLAY=2, VERIFY=3;
    static int code(String text){return StructuralRows.code(text);}
    static String label(int code){return StructuralRows.label(code);}

    private final RouteKernel.Owner owner=new RouteKernel.Owner(SystemClock::elapsedRealtime);
    private final boolean allowTransfer;
    RouteKernelBridge(){this(false);}
    RouteKernelBridge(boolean allowTransfer){this.allowTransfer=allowTransfer;}
    private Phone.Entry app;
    private RouteKernel.Intent intent;
    private ScopeProof scopeProof;
    private Access access;
    private Object generation;
    private Rect bounds;
    private int window,tick,mode;
    private RouteKernel.Task task;
    private RouteKernel.Training training;
    private RouteKernel.Receipt receipt;
    private RouteKernel.Proof proof;
    private Proposal pending;
    // Volatile current full scan only; no raw values enter the learned store.
    private LiveScreen current, acceptedFrom, observedEvidence;
    private int lastAction,lastMarker;
    private final ArrayList<Integer> contributing=new ArrayList<>();

    static final class Proposal {
        final Live.Decision decision;
        private final RouteKernel.Permit permit;
        private final LiveScreen before;
        private Proposal(Live.Decision d,RouteKernel.Permit p,LiveScreen s) {
            decision=d;permit=p;before=s;
        }
    }

    private static int exactTarget(String goal,Phone.Entry app) {
        if (goal==null || app==null || !DirectAccess.ordinary(app) ||
            !DirectAccess.task(goal,Collections.singletonList(app)) || Live.restricted(goal) ||
            Live.guideOnly(goal) || GoalInput.consequence(goal)) return 0;
        ReflexPath path=ReflexPath.compile(goal,app);
        // Existing exact grammar only: a single requested page destination,
        // never free text, a content title, multiple user choices, or a tap.
        return path==null?0:code(path.destination());
    }
    private boolean pinned(LiveScreen screen) {
        return mode!=OFF && screen!=null && access!=null && scopeProof!=null && access.allowed()
            && screen.index==0 && screen.window==window && app.pkg.equals(screen.pkg)
            && bounds.equals(screen.bounds) && !screen.demo && !screen.watch && !screen.reading
            && !screen.drafting && screen.masks.isEmpty()
            && intent.scope.equals(scopeProof.verify(app,screen));
    }
    private static final class Capture {
        final RouteKernel.Frame frame;
        final StructuralRows.Mapping mapping;
        Capture(RouteKernel.Frame frame,StructuralRows.Mapping mapping){this.frame=frame;this.mapping=mapping;}
        int hit(int index){return mapping.hit(index);}
    }
    private Capture frame(LiveScreen screen,int position) {
        if (!pinned(screen) || !screen.lookaheadMenu() || screen.loadingCaption()
                || screen.hits.size()!=screen.options.size()) return null;
        StructuralRows.Row[] rows=new StructuralRows.Row[screen.hits.size()];
        for (int i=0;i<rows.length;i++) {
            LiveScreen.Hit h=screen.hits.get(i);
            if(!h.option.same(screen.options.get(i)))return null;
            boolean nav="nav".equals(h.option.type)&&h.control!=null&&h.control==h.origin&&screen.duplicates(h)==1
                    &&screen.navigation(h.option.label)==i+1&&h.app==screen.index;
            boolean general=h.control==null&&h.origin==null&&h.box==null&&h.action==0&&h.app==screen.index;
            rows[i]=new StructuralRows.Row(h.option.type,h.option.label,nav,general);
        }
        StructuralRows.Mapping mapping=StructuralRows.capture(rows);
        if(mapping==null)return null;
        RouteKernel.Frame result=new RouteKernel.Frame(intent.scope,generation,window,position,mapping.codes(),true,false,true,true);
        return result.shape!=0?new Capture(result,mapping):null;
    }

    /** Caller passes only a complete fresh LiveScreen from LiveAgent.inspect(). */
    int begin(String goal,Phone.Entry approved,LiveScreen initial,ScopeProof proof,Access gate) {
        stop();
        int target=exactTarget(goal,approved);
        if (target==0 || initial==null || initial.bounds==null || proof==null || gate==null || !gate.allowed()
                || initial.heading(label(target))) return OFF;
        RouteKernel.Scope scope=proof.verify(approved,initial);
        if (scope==null || !approved.pkg.equals(initial.pkg)) return OFF;
        app=approved;intent=new RouteKernel.Intent(scope,target);scopeProof=proof;access=gate;
        generation=new Object();bounds=new Rect(initial.bounds);window=initial.window;tick=1;mode=TRAIN;
        Capture first=frame(initial,tick);
        if (first==null) { stop();return OFF; }
        current=initial;
        task=owner.begin(intent,first.frame,allowTransfer);
        if (task!=null) { mode=REPLAY;return REPLAY; }
        training=owner.beginTraining(intent,first.frame);
        if (training==null) { stop();return OFF; }
        return TRAIN;
    }

    /** Bind callbacks to this exact bridge task, not just package/window. */
    Object lease(){return generation;}
    int mode(){return mode;}
    boolean transferring(){return task!=null&&task.transferred;}
    private boolean owns(Object lease){return lease!=null&&generation==lease&&mode!=OFF;}

    /** Offer a normal 10.6 verified Decision with a separate landmark. */
    Proposal prepare(Object lease,String currentGoal,LiveScreen screen) {
        if(!owns(lease)||mode!=REPLAY||pending!=null||receipt!=null)return null;
        if(screen!=current||exactTarget(currentGoal,app)!=intent.target||!pinned(screen)){stop();return null;}
        Capture before=frame(screen,tick);
        if (before==null) { stop();return null; }
        RouteKernel.Permit permit=owner.prepare(task);
        if (permit==null) { stop();return null; }
        int action=before.hit(before.frame.index(permit.actionCode())),marker=before.hit(before.frame.index(permit.markerCode()));
        if (action<=0 || marker<=0 || action==marker) { stop();return null; }
        Live.Decision d=new Live.Decision("choose",action,0,0,"",transferring()?
            "Ik controleer een eerder geziene route naar deze knop.":"Ik volg de bevestigde menuroute.",true);
        d.verified=true;d.markerIndex=marker;
        if (!d.allowed(currentGoal,screen.options,false,screen.vision)) { stop();return null; }
        pending=new Proposal(d,permit,screen);return pending;
    }

    /**
     * Call ONLY inside existing executeChecked, after its full asynchronous
     * preflight and run.reserve. No scanning or waiting inside kernel lock.
     * The supplied action is the existing physical action, never a new one.
     */
    boolean dispatch(Proposal proposal, LiveScreen finalScreen, CheckedAction checked) {
        if(mode!=REPLAY||proposal==null||proposal!=pending)return false;
        if(checked==null||!pinned(finalScreen)){stop();return false;}
        pending=null;
        if (!proposal.before.sameLookaheadMenu(finalScreen,proposal.decision)) { stop();return false; }
        Capture fresh=frame(finalScreen,tick);
        if (fresh==null) { stop();return false; }
        RouteKernel.Receipt accepted=owner.dispatch(proposal.permit,()->fresh.frame,(f,a,m)->{
            // The final physical operation belongs to the existing UI owner.
            // No menu-memory shape grants permission; verify the live lease.
            int action= fresh.hit(a),marker=fresh.hit(m);
            if (!access.allowed() || action!=proposal.decision.index || marker!=proposal.decision.markerIndex)
                return false;
            return checked.perform(finalScreen.hits.get(action-1));
        });
        if (accepted==null) { stop();return false; }
        acceptedFrom=finalScreen;receipt=accepted;lastAction=accepted.action;return true;
    }

    /**
     * Record only the ordinary runner's actually accepted read-only structural
     * navigation. Never call for a proposed, rejected, write, scroll or back action.
     */
    boolean ordinaryAccepted(Object lease,LiveScreen finalScreen,int index) {
        if(!owns(lease)||mode!=TRAIN)return false;
        if(receipt!=null||current==null||!pinned(finalScreen)
            ||!current.key().equals(finalScreen.key())){stop();return false;}
        Capture source=frame(finalScreen,tick);
        if (source==null || index<1 || index>finalScreen.hits.size()) { stop();return false; }
        int action=code(finalScreen.hits.get(index-1).option.label);
        if (source.hit(source.frame.index(action))!=index) { stop();return false; }
        int marker=0;
        for (int m:new int[]{8,9,10}) if (m!=action && source.frame.index(m)>0) { marker=m;break; }
        if (marker==0) { stop();return false; }
        receipt=RouteKernel.Receipt.acceptedByTrustedAdapter(source.frame,action);
        if (receipt==null) { stop();return false; }
        lastAction=action;lastMarker=marker;acceptedFrom=finalScreen;return true;
    }

    /**
     * Consume an accepted receipt on the next independently scanned frame.
     * A still-changing page must be handled by the existing receipt/load clock.
     * This method never treats an Android event, memory or model claim as proof.
     */
    int observed(Object lease,LiveScreen screen) {
        if(!owns(lease)||(mode!=TRAIN&&mode!=REPLAY))return OFF;
        if(receipt==null||!pinned(screen)||acceptedFrom==null
            ||acceptedFrom.key().equals(screen.key())||tick==Integer.MAX_VALUE){
            stop();return OFF;
        }
        int next=tick+1;
        // A terminal page heading is the existing ReflexPath open-page
        // verifier, but only after the actual named destination action.
        boolean evidence=lastAction==intent.target && !screen.loadingCaption()
                && screen.plainPage() && screen.heading(label(intent.target));
        Capture captured=evidence?null:frame(screen,next);
        RouteKernel.Frame observed=evidence?new RouteKernel.Frame(intent.scope,generation,window,next,new int[0],
                true,true,true,true):captured==null?null:captured.frame;
        if (observed==null) { stop();return OFF; }
        if (mode==TRAIN) {
            if (!owner.train(training,receipt,observed,lastMarker)) { stop();return OFF; }
            contributing.add(tick);
            if (evidence) {
                int[] ticks=new int[contributing.size()];
                for (int i=0;i<ticks.length;i++) ticks[i]=contributing.get(i);
                proof=new RouteKernel.Proof(training.token,next,true,ticks);
                mode=VERIFY;observedEvidence=screen;
            }
        } else {
            int result=owner.observe(task,receipt,observed);
            if (result==RouteKernel.FALLBACK) { stop();return OFF; }
            if (result==RouteKernel.VERIFY) { mode=VERIFY;observedEvidence=screen; }
        }
        tick=next;current=screen;receipt=null;acceptedFrom=null;return mode;
    }

    /**
     * The existing independent open-page completion path must accept the live
     * evidence first. True only means a training witness was published, not
     * that this bridge has declared the user's task complete.
     */
    boolean publishOnVerifiedFinish(Object lease,LiveScreen finalEvidence,boolean independentSuccess) {
        if(!owns(lease))return false;
        boolean learned=false;
        if (mode==VERIFY && independentSuccess && observedEvidence!=null && finalEvidence==observedEvidence && pinned(observedEvidence)
                && observedEvidence.plainPage() && !observedEvidence.loadingCaption()
                && observedEvidence.heading(label(intent.target)) && proof!=null && training!=null)
            learned=owner.finishTraining(training,proof);
        stop();
        return learned;
    }

    void stop() {
        owner.stop();mode=OFF;app=null;intent=null;scopeProof=null;access=null;generation=null;bounds=null;
        task=null;training=null;receipt=null;proof=null;pending=null;current=null;acceptedFrom=null;
        observedEvidence=null;lastAction=lastMarker=0;contributing.clear();tick=0;
    }
    void invalidate(boolean enabled) { stop();owner.invalidate(enabled); }
}
