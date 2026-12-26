package nl.lokaal.aiknop;
import java.nio.ByteBuffer;
import java.nio.charset.StandardCharsets;
import java.util.Arrays;
import java.util.zip.CRC32;

/** A large text request uses a disjoint section of the same anonymous
 * descriptor. Publish the checked, sequence-bound body before the small
 * request header. Slots for media, answers and APK updates stay untouched. */
final class Brief {
    static final int MAX=100000;
    static final int OFFSET=1280*1024;
    static final int HEADER=12, LIMIT=HEADER+6*MAX;
    static final String LENGTH="Je opdracht is te lang. Maximaal 100.000 tekens inclusief spaties.";
    static boolean external(String current,String earlier){
        return current.length()>1200||earlier.length()>1200||current.length()+earlier.length()>2000;
    }
    static byte[] encode(int sequence,String current,String earlier){
        if(sequence<=0||!Assistant.clean(current,MAX)||!earlier.isEmpty()&&!Assistant.clean(earlier,MAX))
            throw new IllegalArgumentException("Lengte of tekst");
        byte[] a=current.getBytes(StandardCharsets.UTF_8),b=earlier.getBytes(StandardCharsets.UTF_8);
        try{
            // Assistant.clean already validates every scalar value. UTF-8
            // encoding is lossless here without rebuilding two large Strings.
            return ByteBuffer.allocate(HEADER+a.length+b.length).putInt(sequence).putInt(a.length).putInt(b.length).put(a).put(b).array();
        }finally{Arrays.fill(a,(byte)0);Arrays.fill(b,(byte)0);}
    }
    /** One exact, sequence-rebound body per active task. Never reusable
     * across a run boundary. The caller must not modify the returned array. */
    static final class Memo {
        private String run,current,earlier;
        private byte[] bytes;
        byte[] encode(int sequence,String id,String now,String old){
            if(sequence<=0||id==null)throw new IllegalArgumentException("Volgnummer");
            if(bytes!=null&&id.equals(run)&&now.equals(current)&&old.equals(earlier)){
                for(int i=3;i>=0;i--){bytes[i]=(byte)sequence;sequence>>>=8;}
                return bytes;
            }
            clear();
            bytes=Brief.encode(sequence,now,old);
            run=id;current=now;earlier=old;return bytes;
        }
        void clear(){
            if(bytes!=null)Arrays.fill(bytes,(byte)0);
            bytes=null;run=null;current=null;earlier=null;
        }
    }
    static long checksum(byte[] bytes){
        CRC32 crc=new CRC32();crc.update(bytes);return crc.getValue();
    }
    private Brief(){}
}
