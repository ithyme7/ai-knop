package nl.lokaal.aiknop;

/** Physical display coordinates. IME and system-bar insets overlap. */
final class Dock {
    static int keyboard(int height,int width,int nav,int imeTop,int imeBottom,int imeWidth,int inset,int unit){
        int minimum=48*unit;
        boolean docked=imeWidth>=width*2/3&&imeBottom>=height-nav-12*unit
            &&imeTop>=minimum&&height-imeTop>nav+minimum;
        int keyboard=docked?height-imeTop:inset;
        return keyboard<=nav+minimum||height-keyboard<minimum?0:keyboard-nav;
    }
    static int offset(int available,int reserved,int keyboard,int gap){
        return Math.max(0,Math.min(keyboard+gap,available-reserved));
    }
}
