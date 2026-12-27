package nl.lokaal.aiknop;

/** Pure, fail-closed canonicalizer for a small complete native structural
 * scene. No Android/root/window proof here: all attributes must originate
 * from the independently refreshed traversal, not a model or partial list.
 * No raw shape survives finish(). Not wired into Android yet. */
final class LiteralPrefixShape {
    private static final int CAP=40,MAX_TEXT=96,MAX_SERIAL=4096;
    static final int FRAME=1,LINEAR=2,RELATIVE=3,PASSIVE_SCROLL=4,HEADING=5,BUTTON=6;
    static final int OWN=1,VISIBLE=2,ENABLED=4,UNMASKED=8,WHOLE=16,PASSIVE=32,
        CLICK=64,LEAF=128,HEADING_FLAG=256;
    private static final int BASE=OWN|VISIBLE|ENABLED|UNMASKED|WHOLE;
    static int role(String cls){
        if("android.widget.FrameLayout".equals(cls))return FRAME;
        if("android.widget.LinearLayout".equals(cls))return LINEAR;
        if("android.widget.RelativeLayout".equals(cls))return RELATIVE;
        if("android.widget.ScrollView".equals(cls))return PASSIVE_SCROLL;
        if("android.widget.TextView".equals(cls))return HEADING;
        if("android.widget.Button".equals(cls))return BUTTON;
        return 0;
    }
    static final class Frame{
        private final StringBuilder data=new StringBuilder();
        private final int[][] boxes=new int[CAP][4];
        private final int[] expectedParents=new int[CAP];
        private final int[] buttonNodes=new int[CAP];
        private final String[] buttons=new String[CAP]; // scan-local only
        private final int left,top,right,bottom;
        private int count,scheduled=1,headings,buttonCount,containers;
        private boolean invalid,finished;
        Frame(int left,int top,int right,int bottom){
            this.left=left;this.top=top;this.right=right;this.bottom=bottom;
            expectedParents[0]=-1;
            if(right<=left||bottom<=top||(long)right-left>10000||(long)bottom-top>10000)invalidate();
            else data.append("shape1|").append(right-left).append('|').append(bottom-top).append('|');
        }
        void invalidate(){
            invalid=true;
            for(int i=0;i<data.length();i++)data.setCharAt(i,(char)0);
            data.setLength(0);java.util.Arrays.fill(buttons,null);
        }
        private static boolean validText(String label){
            if(label==null||label.length()==0||label.length()>MAX_TEXT||
                !label.equals(label.trim()))return false;
            for(int i=0;i<label.length();i++){
                char c=label.charAt(i);
                if(Character.isISOControl(c)||Character.getType(c)==Character.FORMAT||
                    Character.isSurrogate(c))return false;
            }
            return true;
        }
        private static String key(String label){
            return java.text.Normalizer.normalize(label,java.text.Normalizer.Form.NFKC)
                .toLowerCase(java.util.Locale.ROOT).replaceAll("(?U)\\s+"," ").trim();
        }
        private boolean contains(int[] parent,int l,int t,int r,int b){
            return l>=parent[0]&&t>=parent[1]&&r<=parent[2]&&b<=parent[3];
        }
        // Exactly the whole visible tree in BFS order. Parent indices and
        // actual child counts establish completeness and structural identity.
        // Screen position is stored only within this ephemeral buffer.
        boolean node(int parent,int children,int role,int flags,int l,int t,int r,int b,String label,String desc,boolean forbidden){
            if(invalid||finished)return false;
            if(forbidden||count>=CAP||count>=scheduled||parent!=expectedParents[count]||children<0||
               children>CAP-scheduled||role<FRAME||role>BUTTON||l<left||t<top||r>right||b>bottom||
               r<=l||b<=t||parent>=0&&!contains(boxes[parent],l,t,r,b)){
                invalidate();return false;
            }
            boolean container=role<=PASSIVE_SCROLL;
            if(container){
                if(flags!=BASE+PASSIVE||children==0||label!=null&&!label.isEmpty()||desc!=null&&!desc.isEmpty()){
                    invalidate();return false;
                }containers++;
            }else{
                int required=role==HEADING?BASE+PASSIVE+LEAF+HEADING_FLAG:BASE+CLICK+LEAF;
                if(flags!=required||children!=0||!validText(label)||desc!=null&&!desc.isEmpty()&&!label.equals(desc)){
                    invalidate();return false;
                }
                if(role==HEADING){if(++headings!=1){invalidate();return false;}}
                else{
                    String normalized=key(label);
                    for(int i=0;i<buttonCount;i++){
                        int[] old=boxes[buttonNodes[i]];
                        if(normalized.equals(buttons[i])||l<old[2]&&r>old[0]&&t<old[3]&&b>old[1]){
                            invalidate();return false;
                        }
                    }
                    buttonNodes[buttonCount]=count;buttons[buttonCount++]=normalized;
                }
            }
            int[] box=boxes[count];box[0]=l;box[1]=t;box[2]=r;box[3]=b;
            for(int i=0;i<children;i++)expectedParents[scheduled++]=count;
            ++count;
            data.append(parent).append(':').append(children).append(':').append(role).append(':')
                .append(l-left).append(':').append(t-top).append(':').append(r-left).append(':').append(b-top).append(':');
            if(!container){data.append(label.length()).append(':').append(label).append(':');
                if(desc!=null)data.append(desc.length()).append(':').append(desc);else data.append('-');}
            data.append('|');
            if(data.length()>MAX_SERIAL){invalidate();return false;}
            return true;
        }
        LiteralPrefixMemory.Fingerprint finish(LiteralPrefixMemory memory,boolean completeAndSafe){
            if(finished)return null;
            finished=true;
            try{
                if(invalid||!completeAndSafe||memory==null||count!=scheduled||count<3||containers==0||headings!=1||buttonCount==0)return null;
                return memory.scene(data.toString());
            }finally{invalidate();}
        }
    }
}
