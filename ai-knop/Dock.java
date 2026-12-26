package nl.lokaal.aiknop;

/** Physical display coordinates. IME and system-bar insets overlap. */
final class Dock {
    static int keyboard(int height,int width,int nav,int imeTop,int imeBottom,int imeWidth,int inset,int unit){
        int minimum=48*unit;
        boolean docked=imeWidth>=width*2/3&&imeBottom>=height-nav-12*unit
            &&imeTop>=minimum&&height-imeTop>nav+minimum;
        // A reliable floating/split IME window is not a docked keyboard. A
        // stale inset must not cause the bar to jump into the middle of an app.
        boolean reported=imeWidth>0&&imeBottom>imeTop;
        int keyboard=docked?height-imeTop:reported?0:inset;
        return keyboard<=nav+minimum||height-keyboard<minimum?0:keyboard-nav;
    }
    static boolean join(boolean ownsEditor,int keyboard,int available,int barHeight){
        return ownsEditor&&keyboard>0&&available-keyboard>=barHeight;
    }
    static int correction(int delta,int previous,int unit,int top,int content,int available){
        int max=24*unit;
        if(Math.abs(delta)<=unit||Math.abs(delta)>max||Math.abs(previous+delta)>max)return 0;
        int target=top+delta;
        return target<0||target+content>available?0:delta;
    }
    static int editorTop(int available,int keyboard,int contentHeight){
        return Math.max(0,available-keyboard-contentHeight);
    }
    static int offset(int available,int reserved,int keyboard,int gap){
        return Math.max(0,Math.min(keyboard+gap,available-reserved));
    }
}
