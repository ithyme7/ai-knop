package nl.lokaal.aiknop;

/** Only the latest double press can start listening. STOP consumes pending
 * work even during the short handoff from Samsung to the underlying app. */
final class SidePress {
    private long serial,epoch;
    private boolean queued;
    boolean queued(){return queued;}
    long queue(StopGate gate){
        epoch=gate.epoch();queued=true;return ++serial;
    }
    void clear(){queued=false;}
    boolean take(long ticket,StopGate gate){
        if(!queued||serial!=ticket)return false;
        queued=false;return gate.current(epoch);
    }
}
