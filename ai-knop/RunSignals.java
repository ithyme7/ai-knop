package nl.lokaal.aiknop;

/** Only event kinds, task-relative time and a temporary A/B/C slot.
 * Nothing typed, read from a screen or supplied by the model fits here.
 * On the main looper. No extra file writes and no callbacks. */
final class RunSignals {
    static final int NONE=0;
    static final int BEGIN=1;
    static final int LAB=2;
    static final int WATCHING=3;
    static final int DIRECT=4;
    static final int OPEN=5;
    static final int SEARCH=6;
    static final int FIELD=7;
    static final int IME=8;
    static final int TOUCH=9;
    static final int SCROLL=10;
    static final int BACK=11;
    static final int TYPE=12;
    static final int REJECT=13;
    static final int STALE=14;
    static final int REPEAT=15;
    static final int PARTIAL=16;
    static final int EMPTY=17;
    static final int NO_EFFECT=18;
    static final int SETTLE=19;
    static final int LATE=20;
    static final int HOLD=21;
    static final int RESUME=22;
    static final int QUESTION=23;
    static final int ANSWER=24;
    static final int REVIEW=25;
    static final int ACCEPT=26;
    static final int SHARE=27;
    static final int VISION=28;
    static final int IMAGE_BUSY=29;
    static final int GUARD=30;
    static final int WINDOW=31;
    static final int DEADLINE=32;
    static final int EXACT=33;
    static final int RESULT=34;
    static final int LABEL=35;
    static final int ACTIVE=36;
    static final int LAB_OK=37;
    static final int INFER=38;
    static final int PROVEN=39;
    static final int UNFINISHED=40;
    static final int PROTECTED=41;
    static final int ERROR=42;
    static final int READ=43;
    static final int DROPPED=44;
    static final int RELOAD=45;
    static final int WAIT_END=46;
    static final int IME_DELAY=47;
    static final int CHANGED=48;
    static final int SAME=49;
    static final int RETRY_IMAGE=50;
    static final int DISABLED=51;
    static final int ARRIVED=52;
    static final int LOCAL_SEARCH=53;
    static final int LOCAL_TAP=54;
    static final int WRITE_FAIL=55;
    static final int REFUSED_IME=56;
    static final int UNCONFIRMED=57;
    static final int REDRAW=58;
    static final int LOADING=59;
    static final int LOADED=60;
    static final int AWAKE=61;
    static final int BUSY=62;
    static final int ADVANCED=63;
    static final int WRITE_DELAY=64;
    static final int FIELD_DELAY=65;
    static final int TASK_ROW=66;
    static final int REVIEW_DUPLICATE=67;
    static final int REVIEW_ICON=68;
    static final int REVIEW_ACTION=69;
    static final int REVIEW_SCOPE=70;
    static final int PART_NULL=71;
    static final int PART_SIZE=72;
    static final int PART_TIME=73;
    static final int PART_CHANGED=74;
    static final int PART_API=75;
    static final int PART_OK=76;
    static final int REFLEX=77;
    static final int LEARNED=78;
    static final int DISCARD=79;
    static final int FALLBACK=80;
    static final int REPOSITION=81;
    static final int REPOSITION_OK=82;
    static final int PAGE_BUSY=83;
    static final int FIND_LOCAL=84;
    static final int FIND_SHOW=85;
    static final int FIND_CONFIRMED=86;
    static final int MOTION_UNKNOWN=87;
    static final int REOBSERVE=88;
    static final int PRIVATE_VIEW=89;
    static final int LOST_VIEW=90;
    static final int INVALID_STEP=91;
    static final int READ_ONLY=92;
    static final int VIEW_SECRET=93;
    static final int VIEW_FOREIGN=94;
    static final int VIEW_MASK=95;
    static final int VIEW_HINT=96;
    static final int VIEW_TEXT=97;
    static final int VIEW_RECHECK=98;
    static final int VIEW_SAFE=99;
    static final int MAX=32;
    // Exact commands issued only from the user's composer. No natural
    // language inference or model-provided string can clear a history.
    static int command(String input){
        if(input==null||input.length()>48)return 0;
        String s=input.trim().toLowerCase(java.util.Locale.ROOT).replaceAll("[ ]+"," ");
        if(s.equals("waar liep de laatste taak vast?"))return 2;
        switch(s){
            case "taaklog":case "ai logs":return 1;
            case "taaklog fout":case "ai logs fout":return 2;
            case "taaklog analyse":case "ai logs analyse":return 3;
            case "taaklog uit":case "ai logs uit":return 4;
            case "taaklog aan":case "ai logs aan":return 5;
            case "taaklog wis":case "ai logs wis":return 6;
            case "testlog":return 8;
            case "testlog aan":return 9;
            case "testlog uit":return 10;
            case "testlog wis":return 11;
            case "snelheid":case "ai snelheid":case "taaklog snelheid":return 7;
            default:return 0;
        }
    }
    private final int[][] rows=new int[MAX][3];
    private int used;
    void add(long ms,int app,int code){
        if(ms<0||app<0||app>2||code<=0||code>VIEW_SAFE)return;
        if(code>=BEGIN&&code<=DIRECT)used=0;
        if(used==MAX){
            // Preserve start and recent events, label any gap explicitly.
            for(int i=1;i<MAX-1;i++)System.arraycopy(rows[i+1],0,rows[i],0,3);
            rows[1][2]=DROPPED;used--;
        }
        int[] row=rows[used++];
        row[0]=(int)Math.min(ms,Integer.MAX_VALUE);row[1]=app;row[2]=code;
    }
    int size(){return used;}
    int[] row(int i){if(i<0||i>=used)throw new IndexOutOfBoundsException();return rows[i];}
    void clear(){used=0;}
    // "raw" is always the nonempty JSONObject encoded by the local link.
    // Append only bounded integers. Preserve the byte limit including UTF-8.
    byte[] frame(String raw){
        try{
            if(used>0&&raw.length()>2&&raw.endsWith("}")){
                StringBuilder out=new StringBuilder(raw.length()+used*22+12);
                out.append(raw,0,raw.length()-1).append(",\"trail\":[");
                for(int i=0;i<used;i++){
                    if(i!=0)out.append(',');
                    int[] r=rows[i];
                    out.append('[').append(r[0]).append(',').append(r[1]).append(',').append(r[2]).append(']');
                }
                out.append("]}");
                if(out.length()<=LinkFrame.LIMIT){
                    try{return LinkFrame.encode(out.toString());}
                    catch(IllegalArgumentException tooManyBytes){/* use original */}
                }
            }
            return LinkFrame.encode(raw);
        }finally{clear();}
    }
}
