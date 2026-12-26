package nl.lokaal.aiknop;

/** In-memory permission to show AI-knop in the user's own screen recording. */
final class RecordingPolicy {
    static final long DURATION=5*60*1000L;
    private long until;
    static int command(String text){
        String s=text.trim().toLowerCase(java.util.Locale.ROOT);
        if(s.equals("opname aan")||s.equals("opnamemodus aan"))return 1;
        if(s.equals("opname uit")||s.equals("opnamemodus uit"))return -1;
        return 0;
    }
    void allow(long now){until=now+DURATION;}
    boolean allowed(long now){return now<until;}
    void reset(){until=0;}
}
