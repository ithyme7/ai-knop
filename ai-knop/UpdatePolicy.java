package nl.lokaal.aiknop;
import java.util.*;

final class UpdatePolicy {
    static final int OFFSET=2*1024*1024, HEADER=12, MAX=2*1024*1024;
    static final int MAGIC=0x41494b31; // AIK1
    static boolean accepts(String self,String target,long current,long next,int advertised,
            Object[] signer,Object[] candidate,String[] permitted,String[] requested){
        if(!"nl.lokaal.aiknop".equals(self)||!self.equals(target)||next<=current||next!=advertised||
           signer==null||candidate==null||signer.length!=1||candidate.length!=1||
           signer[0]==null||!signer[0].equals(candidate[0])||permitted==null||requested==null)return false;
        return Arrays.asList(permitted).containsAll(Arrays.asList(requested));
    }
}
