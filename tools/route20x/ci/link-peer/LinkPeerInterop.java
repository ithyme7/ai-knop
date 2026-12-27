package nl.lokaal.aiknop;
import java.io.*;
import java.util.Base64;
import java.nio.charset.StandardCharsets;

/** Actual pinned LinkFrame codec, invoked with synthetic base64 test lines. */
public final class LinkPeerInterop {
    public static void main(String[] args) throws Exception {
        if(args.length!=1||!("encode".equals(args[0])||"decode".equals(args[0])))throw new IllegalArgumentException();
        BufferedReader in=new BufferedReader(new InputStreamReader(System.in,StandardCharsets.US_ASCII));
        for(String line;(line=in.readLine())!=null;){
            byte[] data=Base64.getDecoder().decode(line);
            try{
                if("encode".equals(args[0])){
                    byte[] slot=LinkFrame.slot(LinkFrame.encode(new String(data,StandardCharsets.UTF_8)));
                    System.out.println(Base64.getEncoder().encodeToString(slot));
                }else if(!LinkFrame.intact(data,data.length)){
                    System.out.println("INVALID");
                }else{
                    String raw=LinkFrame.decode(data,data.length);
                    System.out.println(raw==null?"INVALID":Base64.getEncoder().encodeToString(raw.getBytes(StandardCharsets.UTF_8)));
                }
            }catch(RuntimeException malformed){System.out.println("INVALID");}
        }
    }
}
