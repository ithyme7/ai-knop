package nl.lokaal.aiknop;
import java.nio.charset.StandardCharsets;
import java.util.regex.*;
import java.util.*;

final class LinkFrame {
    static final int OFFSET=16384, LIMIT=12288;
    static final int SLOT=LIMIT+5+8;
    private static final int TAG=0x41494b32; // AIK2
    static final long LIFE=8*60*60*1000L;
    static final Pattern PATH=Pattern.compile("/data/data/com[.]termux/files/home/[.]local/share/ai/vraag-([a-f0-9]{32})[.]bin");
    static String key(String path){
        if(path==null)return null;
        Matcher m=PATH.matcher(path);return m.matches()?m.group(1):null;
    }
    static byte[] encode(String json){return encode(json,false);}
    static byte[] pack(String json){return encode(json,true);}
    private static byte[] encode(String json,boolean tagged){
        byte[] body=json.getBytes(StandardCharsets.UTF_8);
        try{
            if(body.length<2||body.length>LIMIT)throw new IllegalArgumentException("Lengte");
            byte[] out=new byte[tagged?SLOT:5+body.length];
            int n=body.length;
            for(int i=4;i>=0;i--){out[i]=(byte)('0'+n%10);n/=10;}
            System.arraycopy(body,0,out,5,body.length);
            if(tagged)stamp(out,5+body.length);
            return out;
        }finally{Arrays.fill(body,(byte)0);}
    }
    private static int bodyLength(byte[] raw,int length){
        if(length<7||length>raw.length)return -1;
        int n=0;
        for(int i=0;i<5;i++){
            int b=raw[i]-'0';
            if(b<0||b>9)return -1;
            n=n*10+b;
        }
        return n<2||n>LIMIT||n+5>length?-1:n;
    }
    static String decode(byte[] raw,int length){return decodeBody(raw,bodyLength(raw,length));}
    static String checkedDecode(byte[] raw,int length){return decodeBody(raw,checkedLength(raw,length));}
    private static String decodeBody(byte[] raw,int n){
        if(n<0)return null;
        String s=new String(raw,5,n,StandardCharsets.UTF_8);
        return s.indexOf('\ufffd')<0?s:null;
    }
    /** A concurrent read can combine two generations of a single write.
     * The checksum is for torn reads, separate from the session checks. */
    static byte[] slot(byte[] packet){
        if(packet.length<7||packet.length>LIMIT+5)throw new IllegalArgumentException("Lengte");
        byte[] out=Arrays.copyOf(packet,SLOT);
        stamp(out,packet.length);return out;
    }
    private static void stamp(byte[] out,int length){
        java.util.zip.CRC32 crc=new java.util.zip.CRC32();
        crc.update(out,0,length);
        putInt(out,SLOT-8,TAG);putInt(out,SLOT-4,(int)crc.getValue());
    }
    private static void putInt(byte[] raw,int offset,int value){
        for(int i=3;i>=0;i--){raw[offset+i]=(byte)value;value>>>=8;}
    }
    private static int getInt(byte[] raw,int offset){
        return (raw[offset]&255)<<24|(raw[offset+1]&255)<<16|(raw[offset+2]&255)<<8|(raw[offset+3]&255);
    }
    static boolean intact(byte[] raw,int length){return checkedLength(raw,length)>=0;}
    private static int checkedLength(byte[] raw,int length){
        if(length!=SLOT||raw.length<length)return -1;
        if(getInt(raw,SLOT-8)!=TAG)return -1;
        int n=bodyLength(raw,length);
        if(n<0)return -1;
        java.util.zip.CRC32 crc=new java.util.zip.CRC32();
        crc.update(raw,0,n+5);
        return (int)crc.getValue()==getInt(raw,SLOT-4)?n:-1;
    }
    static final class Result {
        final String text, action, name;
        final Goal plan;
        List<String> apps=Collections.emptyList();
        boolean vision;
        int rows,font=17;
        Result(String response,List<String> suggested,boolean image){
            this(response,(Goal)null);
            if(!Assistant.clean(response,500)||suggested.size()>3)throw new IllegalArgumentException();
            for(String s:suggested)if(!Assistant.clean(s,56)||!s.matches("[\\p{L}\\p{N}_][\\p{L}\\p{N}_ ’'+-]*"))
                throw new IllegalArgumentException();
            apps=Collections.unmodifiableList(new ArrayList<>(suggested));vision=image&&!apps.isEmpty();
        }
        Result(String response,String suggestion,int index,List<String> labels){
            if(!Assistant.clean(response,1000))throw new IllegalArgumentException("Antwoord");
            text=response;plan=null;
            String candidate=index>=1&&index<=labels.size()?labels.get(index-1):null;
            name="point".equals(suggestion)&&candidate!=null&&candidate.equals(Assistant.label(candidate))?candidate:"";
            action=!name.isEmpty()?"point":index==0&&("up".equals(suggestion)||"down".equals(suggestion))?suggestion:"none";
        }
        Result(String response,Goal plan){
            if(!Assistant.clean(response,1000))throw new IllegalArgumentException("Antwoord");
            text=response;this.plan=plan;name="";action="none";
        }
    }
}
