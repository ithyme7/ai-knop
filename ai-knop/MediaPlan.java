package nl.lokaal.aiknop;

/** Limits for an explicitly selected attachment. No background capture. */
final class MediaPlan {
    static final int OFFSET=32768, MAX_BYTES=256*1024;
    static int[] size(int width,int height,int max){
        if(width<1||height<1||width>64000||height>64000||max<1)throw new IllegalArgumentException();
        double scale=Math.min(1.0,(double)max/Math.max(width,height));
        return new int[]{Math.max(1,(int)Math.round(scale*width)),Math.max(1,(int)Math.round(scale*height))};
    }
    static long[] samples(long ms){
        if(ms<1||ms>120000)throw new IllegalArgumentException();
        long last=Math.max(0,ms-Math.min(ms/6,120))*1000;
        return ms<800?new long[]{0,last}:new long[]{0,last/2,last};
    }
}
