package nl.lokaal.aiknop;

import java.nio.charset.StandardCharsets;
import java.security.SecureRandom;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.LinkedHashMap;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;

/**
 * Experimental, process-local prefix memory. It never authorizes or performs
 * Android actions. Caller must independently check exact literal goal, trusted
 * profile/install scope, settings, complete native source, current STOP/run,
 * fresh dispatch and actual separate named approval plus terminal proof.
 * Nothing here is wired into the production or study executable yet.
 */
final class LiteralPrefixMemory {
    static final long TTL_MS=300_000, OFFER_MS=250, RUN_MS=60_000;
    static final int CAP=8, MAX_STEPS=4;
    private static final String[] LABELS={"Menu","Meer opties","Bibliotheek","Collecties",
        "Overzicht","Help","Informatie","Info","Home","Startpagina","Library","Overview","More options"};
    private final byte[] salt=new byte[32];
    private final Object fingerprintOwner=new Object();
    private final LinkedHashMap<Fingerprint,Entry> entries=new LinkedHashMap<>();
    private Object scope;
    private long revision=-1,last=-1;
    private Session current;
    LiteralPrefixMemory(){new SecureRandom().nextBytes(salt);}

    // HMAC, separate domains, no raw goal or scene retained or returned.
    // Canonical scene serialization must be bounded and privacy-checked upstream.
    private Fingerprint digest(String value,byte domain,int limit){
        if(value==null||value.isEmpty()||value.length()>limit)return null;
        byte[] raw=value.getBytes(StandardCharsets.UTF_8);
        if(raw.length>limit*4)return null;
        try{
            Mac mac=Mac.getInstance("HmacSHA256");
            mac.init(new SecretKeySpec(salt,"HmacSHA256"));
            mac.update(domain);
            return new Fingerprint(mac.doFinal(raw),domain,fingerprintOwner);
        }catch(java.security.GeneralSecurityException e){return null;}
        finally{Arrays.fill(raw,(byte)0);}
    }
    Fingerprint scene(String completeCanonicalScene){return digest(completeCanonicalScene,(byte)2,4096);}
    static final class Fingerprint{
        private final byte[] value;private final byte domain;private final Object owner;
        private Fingerprint(byte[] value,byte domain,Object owner){this.value=value;this.domain=domain;this.owner=owner;}
        @Override public boolean equals(Object other){
            return other instanceof Fingerprint&&owner==((Fingerprint)other).owner&&domain==((Fingerprint)other).domain&&
                java.security.MessageDigest.isEqual(value,((Fingerprint)other).value);
        }
        @Override public int hashCode(){return Arrays.hashCode(value)*31+domain;}
    }
    private static final class Step{
        final Fingerprint from,to;final int code;
        Step(Fingerprint from,int code,Fingerprint to){this.from=from;this.code=code;this.to=to;}
    }
    private static final class Entry{
        final Step[] steps;final long verified;
        Entry(ArrayList<Step> steps,long now){this.steps=steps.toArray(new Step[0]);verified=now;}
    }
    static final class Session{
        private final Object owner;private final Fingerprint goal;private final long start;
        private final ArrayList<Step> trace=new ArrayList<>();
        private Entry replay;private Fingerprint observed;private int code=-1;
        private Offer offer;private boolean claimed,named,invalid;
        private Session(Object owner,Fingerprint goal,long now){this.owner=owner;this.goal=goal;start=now;}
    }
    static final class Offer{
        private final Session session;private final Fingerprint from;private final int code,step;
        private final long issued;
        private Offer(Session s,Fingerprint from,int code,int step,long now){
            session=s;this.from=from;this.code=code;this.step=step;issued=now;
        }
        String label(){return LABELS[code];}
    }
    private static int code(String label){
        for(int i=0;i<LABELS.length;i++)if(LABELS[i].equals(label))return i;
        return -1;
    }
    private boolean sceneKey(Fingerprint f){return f!=null&&f.domain==2&&f.owner==fingerprintOwner;}
    private static boolean age(long now,long then,long limit){return then>=0&&now>=then&&now-then<=limit;}
    private void close(Session s,boolean eraseRoute){
        if(s==null)return;
        if(eraseRoute&&s.replay!=null&&entries.get(s.goal)==s.replay)entries.remove(s.goal);
        s.invalid=true;s.offer=null;s.claimed=false;s.replay=null;s.trace.clear();s.observed=null;s.code=-1;s.named=false;
        if(current==s)current=null;
    }
    void revoke(){
        close(current,false);entries.clear();scope=null;revision=last=-1;
    }
    private boolean clock(long now){
        if(now<0||now<last){revoke();return false;}
        last=now;entries.entrySet().removeIf(x->!age(now,x.getValue().verified,TTL_MS));return true;
    }
    Session begin(Object trustedScope,long policyRevision,Object owner,String exactGoal,long now,boolean eligible){
        if(!eligible||trustedScope==null||policyRevision<0||owner==null){revoke();return null;}
        if(!clock(now))return null;
        if(scope!=trustedScope||revision!=policyRevision){
            revoke();scope=trustedScope;revision=policyRevision;last=now;
        }
        close(current,false);
        Fingerprint goal=digest(exactGoal,(byte)1,1200);
        if(goal==null)return null;
        current=new Session(owner,goal,now);return current;
    }
    private boolean live(Session s,Object owner,Object trustedScope,long policyRevision,long now,boolean eligible){
        if(!clock(now))return false;
        if(!eligible||scope==null||scope!=trustedScope||revision!=policyRevision){revoke();return false;}
        if(s==null||s!=current||s.invalid||owner!=s.owner)return false;
        if(!age(now,s.start,RUN_MS)){close(s,true);return false;}
        if(s.replay!=null&&entries.get(s.goal)!=s.replay){close(s,false);return false;}
        return true;
    }
    private static boolean visited(Session s,Fingerprint f){
        for(Step step:s.trace)if(f.equals(step.from)||f.equals(step.to))return true;
        return false;
    }
    // Called after full fresh classification, never from an event hint.
    boolean observe(Session s,Object owner,Object trustedScope,long policyRevision,Fingerprint scene,long now,boolean eligible){
        if(!live(s,owner,trustedScope,policyRevision,now,eligible))return false;
        if(!sceneKey(scene)||s.named||s.offer!=null){close(s,true);return false;}
        if(s.observed==null){
            s.observed=scene;
            Entry e=entries.get(s.goal);
            if(e!=null&&e.steps[0].from.equals(scene))s.replay=e;
            return true;
        }
        if(s.code<0){
            if(!scene.equals(s.observed)){close(s,true);return false;}
            return true;
        }
        if(scene.equals(s.observed)||visited(s,scene)||s.trace.size()>=MAX_STEPS){
            close(s,true);return false;
        }
        if(s.replay!=null){
            int i=s.trace.size();
            if(i>=s.replay.steps.length||s.replay.steps[i].code!=s.code||!s.replay.steps[i].to.equals(scene)){
                close(s,true);return false;
            }
        }
        s.trace.add(new Step(s.observed,s.code,scene));s.observed=scene;s.code=-1;return true;
    }
    Offer propose(Session s,Object owner,Object trustedScope,long policyRevision,Fingerprint freshScene,long now,boolean eligible){
        if(!live(s,owner,trustedScope,policyRevision,now,eligible))return null;
        if(!sceneKey(freshScene)||!freshScene.equals(s.observed)||s.code>=0||s.offer!=null||s.named){
            close(s,true);return null;
        }
        if(s.replay==null||s.trace.size()==s.replay.steps.length)return null;
        Step step=s.replay.steps[s.trace.size()];
        if(!step.from.equals(freshScene)){close(s,true);return null;}
        return s.offer=new Offer(s,freshScene,step.code,s.trace.size(),now);
    }
    // One-use proposal, checked before original action reservation. It is
    // consumed whether it passes or fails. The original action gate stays.
    boolean claim(Session s,Object owner,Object trustedScope,long policyRevision,Offer o,Fingerprint freshScene,long now,boolean eligible){
        if(!live(s,owner,trustedScope,policyRevision,now,eligible))return false;
        if(o==null||o!=s.offer||o.session!=s||s.claimed||!sceneKey(freshScene)||
            !freshScene.equals(o.from)||o.step!=s.trace.size()||!age(now,o.issued,OFFER_MS)){
            close(s,true);return false;
        }
        s.claimed=true;return true;
    }
    // Caller provides a receipt of an actual accepted ordinary nav action,
    // from original fresh dispatch. A model proposal or accessibility event
    // alone is insufficient. No unapproved label or named action is learned.
    boolean accepted(Session s,Object owner,Object trustedScope,long policyRevision,Offer o,Fingerprint source,String label,long now,boolean eligible){
        if(!live(s,owner,trustedScope,policyRevision,now,eligible))return false;
        int code=code(label);
        boolean replay=s.replay!=null;
        if(!sceneKey(source)||!source.equals(s.observed)||code<0||s.trace.size()>=MAX_STEPS||s.code>=0||s.named||
            (replay?(o==null||o!=s.offer||!s.claimed||o.code!=code||!age(now,o.issued,OFFER_MS)):o!=null||s.offer!=null)){
            close(s,true);return false;
        }
        s.offer=null;s.claimed=false;s.code=code;return true;
    }
    // Separate actual named review/action checked by caller. This is NOT a
    // stored permission and cannot be replaced by a replayed prefix.
    boolean namedAccepted(Session s,Object owner,Object trustedScope,long policyRevision,Fingerprint source,long now,boolean eligible){
        if(!live(s,owner,trustedScope,policyRevision,now,eligible))return false;
        if(!sceneKey(source)||!source.equals(s.observed)||s.code>=0||s.offer!=null||s.named||
            s.replay!=null&&s.trace.size()!=s.replay.steps.length){close(s,true);return false;}
        s.named=true;return true;
    }
    boolean publish(Session s,Object owner,Object trustedScope,long policyRevision,Fingerprint terminal,long now,boolean eligible,boolean exactTerminalProof){
        if(!live(s,owner,trustedScope,policyRevision,now,eligible))return false;
        boolean ok=exactTerminalProof&&s.named&&sceneKey(terminal)&&!terminal.equals(s.observed)&&
            !visited(s,terminal)&&!s.trace.isEmpty()&&s.code<0&&s.offer==null;
        if(ok){
            entries.remove(s.goal);
            if(entries.size()>=CAP)entries.remove(entries.keySet().iterator().next());
            entries.put(s.goal,new Entry(s.trace,now));
        }
        close(s,!ok);return ok;
    }
    // STOP, pause, failure: no pending proposal or unverified learning survives.
    void abort(Session s){if(s==current)close(s,false);}
    int size(){return entries.size();}
}
