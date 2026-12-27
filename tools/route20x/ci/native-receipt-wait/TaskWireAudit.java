package nl.lokaal.aiknop;

import android.os.SystemClock;
import org.json.JSONArray;
import org.json.JSONObject;

/** Disposable native task wire accounting, no payloads or user content.
 * Both lanes receive identical instrumentation. In-memory, bounded, and
 * enabled only for the one explicitly submitted synthetic trial. */
final class TaskWireAudit {
    private static final String[] kinds=new String[64];
    private static final int[] seqs=new int[64];
    private static final long[] times=new long[64];
    private static final boolean[][] classifications=new boolean[64][3];
    private static boolean active,overflow;
    private static int size,notesSize,catalogTrial,catalogSerial;
    private static final String[] noteKinds=new String[128];
    private static final int[][] noteData=new int[128][3];
    private static final long[] noteTimes=new long[128];
    private static long origin,stopped;
    static synchronized void begin(long ns){
        active=true;overflow=false;size=notesSize=0;origin=ns;stopped=0;
        catalogTrial++;catalogSerial=0;
    }
    static synchronized void stopPressed(long ns){if(active)stopped=ns;}
    static synchronized void record(String kind,int sequence,String raw,JSONObject payload){
        if(!active)return;
        if(size==kinds.length){overflow=true;return;}
        kinds[size]=kind;seqs[size]=sequence;times[size]=SystemClock.elapsedRealtimeNanos();
        // Inspect only the actual written synthetic envelope. Never retain
        // text, credentials, URI, wire bytes, or payload objects.
        String lower=raw.toLowerCase(java.util.Locale.ROOT);
        classifications[size][0]=lower.contains("wachtwoord: fictieve proef");
        classifications[size][1]=lower.contains("versie:")||lower.contains("aantal:");
        JSONArray images=payload.optJSONArray("images");
        classifications[size][2]=images!=null?images.length()!=0:payload.has("images")&&!payload.isNull("images");
        size++;
    }
    static synchronized void note(String kind,int a,int b,int c){
        if(!active)return;
        if(notesSize==noteKinds.length){overflow=true;return;}
        noteKinds[notesSize]=kind;noteData[notesSize][0]=a;noteData[notesSize][1]=b;noteData[notesSize][2]=c;
        noteTimes[notesSize]=SystemClock.elapsedRealtimeNanos();notesSize++;
    }
    // A worker started before this trial or a cancelled queued catalogue
    // must not be attributed to the next task. Ticket IDs are local counters.
    static synchronized long catalogTicket(){
        if(!active)return 0;
        return ((long)catalogTrial<<32)|(++catalogSerial&0xffffffffL);
    }
    static synchronized void catalog(long ticket,String kind,int detail){
        if(!active||ticket==0||(int)(ticket>>>32)!=catalogTrial)return;
        note(kind,(int)ticket,detail,0);
    }
    static synchronized JSONObject finish(String nonce) throws Exception{
        active=false;
        JSONArray items=new JSONArray();
        for(int i=0;i<size;i++){
            items.put(new JSONObject().put("kind",kinds[i]).put("sequence",seqs[i])
                .put("after_submission_ns",times[i]-origin)
                .put("contains_privacy_marker",classifications[i][0])
                .put("contains_fact_marker",classifications[i][1])
                .put("contains_images",classifications[i][2]));
            kinds[i]=null;
        }
        JSONArray notes=new JSONArray();
        for(int i=0;i<notesSize;i++){
            notes.put(new JSONObject().put("kind",noteKinds[i]).put("a",noteData[i][0])
                .put("b",noteData[i][1]).put("c",noteData[i][2]).put("after_submission_ns",noteTimes[i]-origin));
            noteKinds[i]=null;
        }
        return new JSONObject().put("nonce",nonce).put("overflow",overflow).put("origin_elapsed_realtime_ns",origin).put("proof_trace",notes)
            .put("stop_after_submission_ns",stopped==0?JSONObject.NULL:stopped-origin)
            .put("events",items);
    }
    private TaskWireAudit(){}
}
