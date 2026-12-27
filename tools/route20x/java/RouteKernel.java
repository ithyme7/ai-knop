/*
 * Offline pure-Java reference for Android-side structural read navigation.
 * No Android permissions, network, text, stored coordinates, or SDK dependency.
 * Not a replacement for the application's real final scanner and STOP gate.
 */
package route20x;

import java.util.*;

final class RouteKernel {
    static final int CAP = 64, MAX_STEPS = 12, MAX_VARIANTS = 4, MAX_TRANSFER_STEPS = 4;
    static final long TTL_MS = 7L * 24 * 3600 * 1000, TASK_MS = 120000;
    static final int FALLBACK = 0, CONTINUE = 1, VERIFY = 2;

    interface Clock { long now(); }
    interface Scan { Frame fresh(); }
    interface Actuator {
        // Trusted adapter: must additionally test Android's real permission
        // and STOP gate, and synchronously report the actual accepted action.
        boolean apply(Frame finalFrame, int actionIndex, int markerIndex);
    }

    static boolean code(int n) { return n >= 1 && n <= 16; }
    static int bit(int n) { return code(n) ? 1 << (n - 1) : 0; }
    static boolean shape(int n) { return n > 0 && n <= 65535 && Integer.bitCount(n) >= 2; }

    static final class Scope {
        final long app, profile, version;
        Scope(long app, long profile, long version) {
            if (app <= 0 || profile <= 0 || version <= 0) throw new IllegalArgumentException("scope");
            this.app=app; this.profile=profile; this.version=version;
        }
        public boolean equals(Object other) {
            if (!(other instanceof Scope)) return false;
            Scope s=(Scope)other;
            return app==s.app && profile==s.profile && version==s.version;
        }
        public int hashCode() {
            long x=(app*31+profile)*31+version;
            return (int)(x^(x>>>32));
        }
    }

    /** Created only by the trusted, explicit read-only objective adapter. */
    static final class Intent {
        final Scope scope;
        final int target;
        Intent(Scope scope, int target) {
            if (scope==null || !code(target)) throw new IllegalArgumentException("intent");
            this.scope=scope; this.target=target;
        }
        public boolean equals(Object other) {
            if (!(other instanceof Intent)) return false;
            Intent i=(Intent)other;
            return scope.equals(i.scope) && target==i.target;
        }
        public int hashCode() { return scope.hashCode()*31+target; }
    }

    static final class Frame {
        final Scope scope;
        final Object generation;
        final int window, tick, shape;
        final boolean trusted, plain, evidence;
        private final int[] controls;
        Frame(Scope scope,Object generation,int window,int tick,int[] controls,
              boolean plain,boolean evidence,boolean permitted,boolean readOnly) {
            this.scope=scope; this.generation=generation; this.window=window; this.tick=tick;
            this.plain=plain; this.evidence=evidence;
            trusted=scope!=null && generation!=null && window>=0 && tick>0 && permitted && readOnly;
            this.controls=controls==null || controls.length>16 ? new int[0] : controls.clone();
            int mask=0;
            if (trusted && plain && !evidence) {
                for (int c:this.controls) {
                    int b=bit(c);
                    if (b==0 || (mask&b)!=0) { mask=0; break; }
                    mask|=b;
                }
            }
            this.shape=shape(mask)?mask:0;
        }
        int index(int action) {
            if ((shape&bit(action))==0) return 0;
            for (int i=0;i<controls.length;i++) if (controls[i]==action) return i+1;
            return 0;
        }
        boolean sameSource(Frame other) {
            return other!=null && shape!=0 && other.shape==shape && generation==other.generation
                && scope.equals(other.scope) && window==other.window && tick==other.tick;
        }
        boolean nextTo(Frame before) {
            return trusted && before!=null && before.trusted && generation==before.generation
                && scope.equals(before.scope) && window==before.window && before.tick<Integer.MAX_VALUE
                && tick==before.tick+1;
        }
    }

    static final class Step {
        final int shape, action, marker;
        Step(int shape,int action,int marker) {
            if (!shape(shape) || !code(action) || !code(marker) || action==marker
                || (shape&bit(action))==0 || (shape&bit(marker))==0) throw new IllegalArgumentException("step");
            this.shape=shape; this.action=action; this.marker=marker;
        }
        public boolean equals(Object other) {
            if (!(other instanceof Step)) return false;
            Step s=(Step)other;
            return shape==s.shape && action==s.action && marker==s.marker;
        }
        public int hashCode() { return (shape*31+action)*31+marker; }
    }

    static final class Witness {
        final Intent intent;
        private final Step[] steps;
        Witness(Intent intent,List<Step> path) {
            if (intent==null || path==null || path.isEmpty() || path.size()>MAX_STEPS)
                throw new IllegalArgumentException("route");
            this.intent=intent; steps=path.toArray(new Step[path.size()]);
            Set<Integer> shapes=new HashSet<Integer>();
            int actions=0;
            for (Step step:steps) {
                if (step==null || !shapes.add(step.shape) || (actions&bit(step.action))!=0)
                    throw new IllegalArgumentException("repeated step");
                actions|=bit(step.action);
            }
            if (steps[steps.length-1].action!=intent.target) throw new IllegalArgumentException("target");
        }
        Step at(int position) { return steps[position]; }
        int size() { return steps.length; }
        public boolean equals(Object other) {
            if (!(other instanceof Witness)) return false;
            Witness w=(Witness)other;
            return intent.equals(w.intent) && Arrays.equals(steps,w.steps);
        }
        public int hashCode() { return intent.hashCode()*31+Arrays.hashCode(steps); }
    }

    static final class Stored {
        final Witness witness;
        final long seen;
        Stored(Witness w,long seen) { witness=w; this.seen=seen; }
        boolean live(long now) { return now>=seen && now-seen>=0 && now-seen<TTL_MS; }
    }
    static final class Key {
        final Intent intent;
        final int shape;
        Key(Intent intent,int shape) { this.intent=intent; this.shape=shape; }
        public boolean equals(Object other) {
            if (!(other instanceof Key)) return false;
            Key k=(Key)other;
            return shape==k.shape && intent.equals(k.intent);
        }
        public int hashCode() { return intent.hashCode()*31+shape; }
    }
    static final class Suffix {
        final Stored entry;
        final int offset;
        Suffix(Stored entry,int offset) { this.entry=entry; this.offset=offset; }
        Step at(int position) { return entry.witness.at(offset+position); }
        int size() { return entry.witness.size()-offset; }
        boolean samePath(Suffix other) {
            if (size()!=other.size()) return false;
            for (int i=0;i<size();i++) if (!at(i).equals(other.at(i))) return false;
            return true;
        }
    }

    /** Index groups share an immutable allocation-free hot lookup result.
     * If any witness has not yet started or expired, use the bounded slow
     * path instead of trusting an old precomputed representative.
     */
    private static final class Group {
        private final List<Suffix> all, hot;
        private final long oldest, newest;
        Group(List<Suffix> variants) {
            all=Collections.unmodifiableList(new ArrayList<Suffix>(variants));
            long first=Long.MAX_VALUE,last=0;
            for (Suffix s:all) {
                first=Math.min(first,s.entry.seen);
                last=Math.max(last,s.entry.seen);
            }
            oldest=first; newest=last;
            hot=choose(all);
        }
        private static List<Suffix> choose(List<Suffix> source) {
            List<Suffix> unique=new ArrayList<Suffix>(MAX_VARIANTS);
            for (Suffix s:source) {
                int duplicate=-1;
                for (int i=0;i<unique.size();i++) if (s.samePath(unique.get(i))) { duplicate=i; break; }
                // Identical observed suffixes carry the same decisions.
                // Keep the newest live witness so the older duplicate's
                // expiry cannot unnecessarily interrupt this active task.
                if (duplicate>=0) {
                    if (s.entry.seen>unique.get(duplicate).entry.seen) unique.set(duplicate,s);
                    continue;
                }
                if (unique.size()==MAX_VARIANTS) return Collections.emptyList();
                unique.add(s);
            }
            return Collections.unmodifiableList(unique);
        }
        List<Suffix> live(long now) {
            if (now>=newest && now-oldest>=0 && now-oldest<TTL_MS) return hot;
            List<Suffix> fresh=new ArrayList<Suffix>();
            for (Suffix s:all) if (s.entry.live(now)) fresh.add(s);
            return choose(fresh);
        }
    }

    /** Owner-confined, immutable suffix lists; no persisted data in this port. */
    static final class Index {
        private final List<Stored> entries=new ArrayList<Stored>();
        private final Map<Key,Group> index=new HashMap<Key,Group>();
        private boolean enabled=true;
        private long revision;
        void invalidate(boolean enabled) {
            entries.clear(); index.clear(); this.enabled=enabled; revision++;
        }
        private void rebuild() {
            Map<Key,List<Suffix>> building=new HashMap<Key,List<Suffix>>();
            for (Stored entry:entries) {
                Witness w=entry.witness;
                for (int i=0;i<w.size();i++) {
                    Key key=new Key(w.intent,w.at(i).shape);
                    List<Suffix> group=building.get(key);
                    if (group==null) { group=new ArrayList<Suffix>(); building.put(key,group); }
                    group.add(new Suffix(entry,i));
                }
            }
            index.clear();
            for (Map.Entry<Key,List<Suffix>> e:building.entrySet())
                index.put(e.getKey(),new Group(e.getValue()));
            revision++;
        }
        // Only Owner.finishTraining() may publish into a production instance.
        private boolean save(Witness witness,long now) {
            if (!enabled || witness==null || now<0) return false;
            for (Iterator<Stored> it=entries.iterator();it.hasNext();) if (!it.next().live(now)) it.remove();
            int same=0;
            for (int i=0;i<entries.size();i++) {
                Witness w=entries.get(i).witness;
                if (w.equals(witness)) {
                    entries.set(i,new Stored(witness,now)); rebuild(); return true;
                }
                if (w.intent.equals(witness.intent) && w.at(0).shape==witness.at(0).shape) same++;
            }
            if (same>=MAX_VARIANTS || entries.size()>=CAP) { rebuild(); return false; }
            entries.add(new Stored(witness,now)); rebuild(); return true;
        }
        List<Suffix> lookup(Intent intent,Frame current,long now) {
            if (!enabled || intent==null || current==null || current.shape==0
                || !intent.scope.equals(current.scope)) return Collections.emptyList();
            Group source=index.get(new Key(intent,current.shape));
            return source==null?Collections.<Suffix>emptyList():source.live(now);
        }
        // Cross-intent transfer is not a new learned witness. It reuses
        // only a bounded prefix of an independently completed prior task.
        // The last action is the explicitly requested, previously visible
        // destination. It still needs a fresh actual check and terminal proof.
        List<Suffix> transfer(Intent intent,Frame current,long now) {
            if (!enabled || intent==null || current==null || current.shape==0
                || !intent.scope.equals(current.scope) || current.index(intent.target)>0
                || index.containsKey(new Key(intent,current.shape))) return Collections.emptyList();
            Suffix unique=null;
            for (Stored entry:entries) {
                Witness known=entry.witness;
                if (!entry.live(now) || !known.intent.scope.equals(intent.scope)
                    || known.intent.target==intent.target) continue;
                for (int i=0;i<known.size();i++) {
                    if (known.at(i).shape!=current.shape) continue;
                    List<Step> path=new ArrayList<Step>(MAX_TRANSFER_STEPS);
                    for (int j=i;j<known.size() && path.size()<MAX_TRANSFER_STEPS;j++) {
                        Step observed=known.at(j);
                        if ((observed.shape&bit(intent.target))==0) {
                            path.add(observed);
                            continue;
                        }
                        // The target first became visible here. Preserve the
                        // actually observed distinct landmark. Never invent
                        // a marker or continue past this screen.
                        if (path.isEmpty() || observed.marker==intent.target) break;
                        path.add(new Step(observed.shape,intent.target,observed.marker));
                        try {
                            Suffix candidate=new Suffix(new Stored(new Witness(intent,path),entry.seen),0);
                            if (unique!=null && !unique.samePath(candidate)) return Collections.emptyList();
                            if (unique==null || candidate.entry.seen>unique.entry.seen) unique=candidate;
                        } catch (IllegalArgumentException unsafe) { return Collections.emptyList(); }
                        break;
                    }
                }
            }
            return unique==null?Collections.<Suffix>emptyList():Collections.singletonList(unique);
        }
        // Matched linear implementation for the isolated JVM benchmark.
        // Same scope, shape, expiry, suffix and ambiguity rules.
        List<Suffix> linear(Intent intent,Frame current,long now) {
            if (!enabled || intent==null || current==null || current.shape==0
                || !intent.scope.equals(current.scope)) return Collections.emptyList();
            List<Suffix> found=new ArrayList<Suffix>();
            for (Stored entry:entries) {
                if (!entry.live(now) || !entry.witness.intent.equals(intent)) continue;
                for (int i=0;i<entry.witness.size();i++)
                    if (entry.witness.at(i).shape==current.shape) found.add(new Suffix(entry,i));
            }
            return Group.choose(found);
        }
    }

    /** Accepted Android receipt, created at the trusted actuation boundary. */
    static final class Receipt {
        final Frame source;
        final int action;
        private Receipt(Frame source,int action) { this.source=source; this.action=action; }
        static Receipt acceptedByTrustedAdapter(Frame source,int action) {
            return source!=null && source.index(action)>0?new Receipt(source,action):null;
        }
    }
    /** Separate verifier supplies the exact current task and contributing ticks. */
    static final class Proof {
        final Object token;
        final int tick;
        final boolean success;
        private final int[] ticks;
        Proof(Object token,int tick,boolean success,int[] ticks) {
            this.token=token; this.tick=tick; this.success=success;
            this.ticks=ticks==null?new int[0]:ticks.clone();
        }
    }
    static final class Training {
        final Object token=new Object();
        private final Intent intent;
        private final List<Step> path=new ArrayList<Step>();
        private final List<Integer> ticks=new ArrayList<Integer>();
        private Frame frame;
        private final long started;
        private Training(Intent intent,Frame frame,long started) {
            this.intent=intent; this.frame=frame; this.started=started;
        }
    }

    static final class Permit {
        private final Task task;
        private final Frame before;
        private final Step step;
        private Permit(Task task,Frame before,Step step) { this.task=task; this.before=before; this.step=step; }
        // Closed navigation codes only. No raw frame, coordinates or node
        // access. The Android adapter maps them using the actual final scan.
        int actionCode() { return step.action; }
        int markerCode() { return step.marker; }
    }
    static final class Task {
        final Object token=new Object();
        private final Intent intent;
        private final long started, revision;
        // Diagnostic classification only. Never published as a learned fact.
        final boolean transferred;
        // The group is immutable and bounded by MAX_VARIANTS. Prune with a
        // per-task bitmask: no list construction during prepare/dispatch/
        // observe. Pruned variants never re-enter this task.
        private final List<Suffix> routes;
        private int remainingMask;
        private Frame frame;
        private int position;
        private Permit pending;
        private Receipt awaiting;
        private Task(Intent intent,Frame frame,List<Suffix> routes,long started,long revision,boolean transferred) {
            this.intent=intent; this.frame=frame; this.routes=routes;this.transferred=transferred;
            this.remainingMask=(1<<routes.size())-1;
            this.started=started; this.revision=revision;
        }
    }

    /**
     * Single-owner reference for serializing STOP, memory invalidation and
     * final scan/dispatch. The physical UI adapter must use the existing
     * Android StopGate/TaskLease and must NOT call this from an untrusted thread.
     */
    static final class Owner {
        private final Clock clock;
        private final Index memory=new Index();
        private Task active;
        private Training training;
        private boolean dispatching;
        Owner(Clock clock) { this.clock=Objects.requireNonNull(clock); }

        synchronized void stop() { active=null; training=null; }
        synchronized void invalidate(boolean enabled) { stop(); memory.invalidate(enabled); }
        private boolean timely(long started) {
            long now=clock.now(); return now>=started && now-started>=0 && now-started<TASK_MS;
        }
        private boolean valid(Task task) {
            return task!=null && active==task && memory.enabled && task.revision==memory.revision && timely(task.started)
                && task.remainingMask!=0;
        }
        private boolean valid(Training session) {
            return session!=null && training==session && memory.enabled && timely(session.started);
        }
        private boolean startOK(Intent intent,Frame frame) {
            return !dispatching && memory.enabled && intent!=null && frame!=null && frame.shape!=0
                    && intent.scope.equals(frame.scope) && clock.now()>=0;
        }
        synchronized Training beginTraining(Intent intent,Frame frame) {
            if (dispatching) return null;
            stop();
            if (!startOK(intent,frame)) return null;
            training=new Training(intent,frame,clock.now()); return training;
        }
        synchronized boolean train(Training s,Receipt receipt,Frame after,int marker) {
            if (s!=training) return false;
            if (!valid(s) || receipt==null || !s.frame.sameSource(receipt.source)
                || after==null || !after.nextTo(receipt.source) || !after.plain
                || (!after.evidence && after.shape==0) || s.path.size()>=MAX_STEPS
                || receipt.source.index(marker)==0 || marker==receipt.action || after.shape==s.frame.shape) {
                training=null; return false;
            }
            for (Step prior:s.path) {
                if (prior.shape==s.frame.shape || prior.shape==after.shape || prior.action==receipt.action) {
                    training=null; return false;
                }
            }
            s.path.add(new Step(s.frame.shape,receipt.action,marker));
            s.ticks.add(s.frame.tick); s.frame=after;
            return true;
        }
        synchronized boolean finishTraining(Training s,Proof proof) {
            if (s!=training) return false;
            boolean ok=valid(s) && s.frame.evidence && proof!=null && proof.token==s.token
                && proof.tick==s.frame.tick && proof.success && proof.ticks.length==s.ticks.size();
            if (ok) for (int i=0;i<proof.ticks.length;i++) if (proof.ticks[i]!=s.ticks.get(i)) ok=false;
            training=null;
            if (!ok) return false;
            try { return memory.save(new Witness(s.intent,s.path),clock.now()); }
            catch (IllegalArgumentException ex) { return false; }
        }
        synchronized Task begin(Intent intent,Frame frame) {return begin(intent,frame,false);}
        synchronized Task begin(Intent intent,Frame frame,boolean allowTransfer) {
            if (dispatching) return null;
            stop();
            if (!startOK(intent,frame)) return null;
            List<Suffix> routes=memory.lookup(intent,frame,clock.now());
            boolean transferred=false;
            if (routes.isEmpty() && allowTransfer) {
                routes=memory.transfer(intent,frame,clock.now());
                transferred=!routes.isEmpty();
            }
            if (routes.isEmpty()) return null;
            active=new Task(intent,frame,routes,clock.now(),memory.revision,transferred); return active;
        }
        private int matching(Task task) {
            int bits=task.remainingMask,found=0;
            long now=clock.now();
            while(bits!=0) {
                int i=Integer.numberOfTrailingZeros(bits);
                int bit=1<<i;bits&=bits-1;
                Suffix s=task.routes.get(i);
                if (s.entry.live(now) && task.position<s.size() && s.at(task.position).shape==task.frame.shape) found|=bit;
            }
            return found;
        }
        synchronized Permit prepare(Task task) {
            if (dispatching) return null;
            if (!valid(task)) { if (active==task) active=null; return null; }
            if (task.pending!=null || task.awaiting!=null) return null;
            int options=matching(task);
            if (options==0) { active=null; return null; }
            int first=Integer.numberOfTrailingZeros(options);
            Step chosen=task.routes.get(first).at(task.position);
            // Every still live variant must agree on BOTH action and marker.
            for(int bits=options&(options-1);bits!=0;bits&=bits-1) {
                Suffix s=task.routes.get(Integer.numberOfTrailingZeros(bits));
                if (!chosen.equals(s.at(task.position))) { active=null; return null; }
            }
            task.remainingMask=options;
            task.pending=new Permit(task,task.frame,chosen); return task.pending;
        }
        synchronized Receipt dispatch(Permit permit,Scan scan,Actuator actuator) {
            if (dispatching || permit==null) return null;
            Task task=permit.task;
            if (!valid(task)) { if (active==task) active=null; return null; }
            if (task.pending!=permit) return null;
            task.pending=null; // consume even if final scan fails
            dispatching=true;
            try {
                Frame fresh=scan.fresh();
                if (!valid(task) || !permit.before.sameSource(fresh) || (task.remainingMask=matching(task))==0) {
                    if (active==task) active=null; return null;
                }
                int action=fresh.index(permit.step.action),marker=fresh.index(permit.step.marker);
                if (action==0 || marker==0 || action==marker || !valid(task)) {
                    if (active==task) active=null; return null;
                }
                boolean accepted=actuator.apply(fresh,action,marker);
                if (!accepted || !valid(task)) { if (active==task) active=null; return null; }
                task.awaiting=new Receipt(fresh,permit.step.action); return task.awaiting;
            } catch (RuntimeException ex) {
                if (active==task) active=null; return null; // uncertain effect: no retry
            } finally { dispatching=false; }
        }
        synchronized int observe(Task task,Receipt receipt,Frame after) {
            if (dispatching) return FALLBACK;
            if (!valid(task)) { if (active==task) active=null; return FALLBACK; }
            if (receipt==null || task.awaiting!=receipt || after==null || !after.nextTo(receipt.source) || !after.plain
                || (task.remainingMask=matching(task))==0) { active=null; return FALLBACK; }
            task.awaiting=null; task.frame=after; task.position++;
            if (after.evidence) {
                active=null;
                // A transferred prefix did not previously verify the new
                // terminal action. Only its actual requested action can
                // reach the independent verifier, never an intermediate.
                return task.transferred && receipt.action!=task.intent.target ? FALLBACK:VERIFY;
            } // never declare success here
            // Irreversibly narrow variants only using the actual frame.
            if (after.shape==0 || (task.remainingMask=matching(task))==0) { active=null; return FALLBACK; }
            return CONTINUE;
        }
        synchronized int available(Intent intent,Frame frame) { return memory.lookup(intent,frame,clock.now()).size(); }
        synchronized int linearForBenchmark(Intent intent,Frame frame) { return memory.linear(intent,frame,clock.now()).size(); }
    }
}
