package nl.lokaal.aiknop;

/** Bounded local animation envelope. No Android dependency, scheduler or text data. */
final class EdgeMotion {
    static final long WAVE_MS=720, DECAY_MS=500, ACTIVATE_MS=650, SEND_MS=760;
    private long opened=-1, wave=-1, last=-1, sent=-1;
    private float charge;
    void open(long now){opened=now;wave=last=sent=-1;charge=0;}
    void edit(long now){
        charge=Math.min(1f,level(now)+.34f);last=now;
        if(wave<0||now-wave>=WAVE_MS)wave=now;
    }
    void send(long now){sent=now;wave=last=-1;charge=0;}
    void clear(){opened=wave=last=sent=-1;charge=0;}
    static float progress(long now,long start,long duration){
        return start<0?1f:Math.max(0f,Math.min(1f,(now-start)/(float)duration));
    }
    static float ease(float x){return x*x*(3f-2f*x);}
    float level(long now){float rest=1f-progress(now,last,DECAY_MS);return charge*rest*rest;}
    float wave(long now){return progress(now,wave,WAVE_MS);}
    float activation(long now){return progress(now,opened,ACTIVATE_MS);}
    float sending(long now){return progress(now,sent,SEND_MS);}
    boolean textMoving(long now){return wave(now)<1f;}
    boolean moving(long now){return activation(now)<1f||sending(now)<1f||level(now)>.001f;}
    float intensity(long now){
        float a=1f-activation(now),s=1f-sending(now);
        return Math.min(1f,.30f*a*a+.48f*level(now)+.52f*s*s);
    }
    float rotation(long now){
        if(sending(now)<1f)return 360f*ease(sending(now));
        if(activation(now)<1f)return 360f*ease(activation(now));
        return 0f;
    }
}
