package nl.lokaal.aiknop;

import java.util.Arrays;

/** Remember one exact unsuccessful read, never a successful action.
 *  Always reread the actual descriptor before using this memo. */
final class SlotMemo {
    private final byte[] last;
    private boolean present;
    SlotMemo(int size){last=new byte[size];}
    boolean same(byte[] raw,int length){
        return present&&length==last.length&&Arrays.equals(last,raw);
    }
    void remember(byte[] raw,int length){
        if(length!=last.length||raw.length!=last.length){clear();return;}
        System.arraycopy(raw,0,last,0,last.length);present=true;
    }
    void clear(){
        if(present)Arrays.fill(last,(byte)0);
        present=false;
    }
}
