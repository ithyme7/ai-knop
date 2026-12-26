package nl.lokaal.aiknop;

/** Start cancelling on contact, including a second finger during a drawing.
 * The remainder of the gesture must never arrive on the replacement bar. */
final class StopGate {
    // Conservative swept bounds. Reject the whole gesture even if only
    // the middle could cross the button, regardless of bar placement.
    static boolean clearPath(int left,int top,int right,int bottom,int x,int y,int u,int v){
        return left<right&&top<bottom&&(Math.max(x,u)<left||Math.min(x,u)>right||
                Math.max(y,v)<top||Math.min(y,v)>bottom);
    }
    static final int PASS=0,STOP=1,CONSUME=2;
    private boolean captured;
    private long releaseAt;
    private long epoch;
    long epoch(){return epoch;}
    boolean current(long token){return epoch==token;}
    boolean ready(long now){return now>=releaseAt;}
    void invalidate(){epoch++;}
    void pressed(long now){invalidate();releaseAt=now+320;}
    int touch(boolean fresh,boolean contact,boolean end,boolean inside,long now){
        if(fresh)captured=now<releaseAt;
        if(captured){
            if(end)captured=false;
            return CONSUME;
        }
        if(contact&&inside){captured=true;return STOP;}
        return PASS;
    }
}
