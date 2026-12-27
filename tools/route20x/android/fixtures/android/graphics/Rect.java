package android.graphics;
/** Host-only test double, not an Android implementation. */
public final class Rect {
    public final int left,top,right,bottom;
    public Rect(int l,int t,int r,int b){left=l;top=t;right=r;bottom=b;}
    public Rect(Rect o){this(o.left,o.top,o.right,o.bottom);}
    public boolean equals(Object obj){
        if(!(obj instanceof Rect))return false;
        Rect r=(Rect)obj;return left==r.left&&top==r.top&&right==r.right&&bottom==r.bottom;
    }
    public int hashCode(){return ((left*31+top)*31+right)*31+bottom;}
}
