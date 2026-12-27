package nl.lokaal.aiknop;
public class TestDock {
    static int checks;
    static void ok(boolean b){if(!b)throw new AssertionError(checks);checks++;}
    public static void main(String[] args){
        for(int d:new int[]{1,2,3,4}){
            for(int[] screen:new int[][]{{320,640},{360,780},{384,832},{412,915},{432,960},{800,360},{915,412}}){
                int w=screen[0]*d,h=screen[1]*d;
                for(int nav:new int[]{0,24*d,48*d}){
                    int docked=h*42/100,top=h-docked,safe=h-nav-d*26;
                    int fromWindow=Dock.keyboard(h,w,nav,top,h-nav,w,0,d);
                    int fromMetrics=Dock.keyboard(h,w,nav,0,0,0,docked,d);
                    ok(fromWindow==docked-nav&&fromMetrics==fromWindow);
                    ok(Dock.keyboard(h,w,nav,top,h,w,docked,d)==fromWindow);
                    ok(Dock.keyboard(h,w,nav,0,h,w,0,d)==0);
                    ok(Dock.keyboard(h,w,nav,top,h*4/5,w/2,0,d)==0);
                    ok(Dock.keyboard(h,w,nav,0,0,0,nav,d)==0);
                    int bar=56*d;
                    int bottom=h-nav-Dock.offset(safe,bar,fromWindow,0);
                    ok(bottom==top&&bottom-bar>=26*d);
                    ok(Dock.offset(safe,bar,h,5*d)==safe-bar);
                    ok(Dock.offset(safe,bar,0,5*d)==5*d);
                    ok(!Dock.join(false,fromWindow,safe,bar)&&Dock.join(true,fromWindow,safe,bar));
                    ok(!Dock.join(true,0,safe,bar));
                    ok(!Dock.join(true,safe-1,safe,bar));
                    ok(Dock.correction(8*d,0,d,20*d,bar,safe)==8*d);
                    ok(Dock.correction(-8*d,0,d,20*d,bar,safe)==-8*d);
                    ok(Dock.correction(25*d,0,d,20*d,bar,safe)==0);
                    ok(Dock.correction(8*d,20*d,d,20*d,bar,safe)==0);
                    ok(Dock.correction(-8*d,0,d,2*d,bar,safe)==0);
                    for(int reply:new int[]{0,64*d,120*d}){
                        int content=Math.min(bar+reply,safe-fromWindow);
                        int y=Dock.editorTop(safe,fromWindow,content);
                        ok(y>=0&&y+content==safe-fromWindow);
                    }
                    ok(Dock.keyboard(h,w,nav,top,h*4/5,w/2,docked,d)==0);
                    int width=w;
                    int text=width-(46+46+70+18+(width-12*d<365*d?0:44))*d;
                    ok(text>=140*d);
                }
            }
        }
        System.out.println("OK "+checks+" dock geometry checks, portrait, landscape, navigation, IME fallback, floating keyboard, input and STOP");
    }
}
