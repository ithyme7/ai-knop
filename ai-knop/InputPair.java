package nl.lokaal.aiknop;

import java.util.NoSuchElementException;

/** Bounded, single-session schedule and receipts for the optional input comparison. */
final class InputPair {
    static final int WARM=4, NATIVE=44, SITE=24;
    private static final long LIMIT_NS=4_000_000_000L;
    static String label(int n){
        if(n<0||n>=1<<24)throw new IllegalArgumentException();
        StringBuilder out=new StringBuilder("Skytest");
        for(int i=0;i<6;i++,n>>>=4)out.append((char)('a'+(n&15)));
        return out.toString();
    }
    static String command(int n){return "click(text,"+label(n)+")";}
    // Accept only the editor's one synthetic text click. No variables, second
    // action, coordinate, user-selected target, gesture or global command.
    static boolean accepts(String blurb,int n,boolean classic){
        if(blurb==null||blurb.length()>1200)return false;
        int got=0;
        for(String row:blurb.replace("\r\n","\n").split("\n")){
            String s=row.trim();
            if(s.isEmpty())continue;
            if(!classic&&(s.equals("Actions To Perform: "+command(n))||
                          s.equals("Actions To Perform : "+command(n))||
                          s.equals(command(n)))){
                if(got!=0)return false;
                got=7;continue;
            }
            if(classic){
                if(got==0&&s.matches("Type *: *Text")){got=1;continue;}
                if(got==1&&s.matches("Value *: *"+label(n))){got=3;continue;}
                if(got==3&&s.matches("Action *: *Click")){got=7;continue;}
            }
            if(s.matches("(?:Not In AutoInput|Not In Tasker) *: *true")||
               s.matches("Check Millis *: *[0-9]{1,5}")||s.matches("Separator *: *,"))continue;
            return false;
        }
        return got==7;
    }
    static int route(int i){
        if(i<0||i>=NATIVE+SITE)throw new NoSuchElementException();
        int at=i>=NATIVE?i-NATIVE:i;
        // ABBA then BAAB, alternated within each surface.
        return (at^(at>>1)^(at>>2))&1;
    }
    int index;
    private boolean stopped;
    private long begin=-1,sent=-1,returned=-1,clicked=-1,visible=-1,verified=-1;
    boolean active(int i){return !stopped&&i==index&&i<NATIVE+SITE;}
    void stop(){stopped=true;}
    void begin(int i,long now){
        if(!active(i)||begin!=-1||now<0)throw new IllegalStateException();
        begin=now;
    }
    void send(int i,long now){
        if(!active(i)||begin<0||now<begin||sent!=-1)throw new IllegalStateException();
        sent=now;
    }
    private void valid(int i,long now){
        if(!active(i)||sent<0||now<sent||now-sent>LIMIT_NS)throw new IllegalStateException();
    }
    void returned(int i,long now){
        valid(i,now);
        if(returned!=-1)throw new IllegalStateException();
        returned=now;
    }
    void effect(int i,long now){
        valid(i,now);
        if(clicked!=-1)throw new IllegalStateException();
        clicked=now;
    }
    void frame(int i,long now){
        valid(i,now);
        if(clicked<0||now<clicked||visible!=-1)throw new IllegalStateException();
        visible=now;
    }
    void checked(int i,long now){
        valid(i,now);
        if(clicked<0||now<clicked||verified!=-1)throw new IllegalStateException();
        verified=now;
    }
    long[] take(int i){
        if(!active(i)||visible<0||verified<0||returned<0)return null;
        long[] row={i,i<NATIVE?0:1,route(i),sent-begin,returned-sent,clicked-sent,visible-sent,verified-sent};
        index++;
        begin=sent=returned=clicked=visible=verified=-1;
        return row;
    }
}
