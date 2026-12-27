package nl.lokaal.aiknop;

final class StructuralRowsTest {
    private static int checked;
    private static StructuralRows.Row nav(String label){return new StructuralRows.Row("nav",label,true,false);}
    private static StructuralRows.Row back(){return new StructuralRows.Row("back","Eén scherm terug",false,true);}
    private static StructuralRows.Row search(){return new StructuralRows.Row("search","Zoeken in deze app",false,true);}
    private static void yes(boolean condition){if(!condition)throw new AssertionError("case "+checked);checked++;}
    private static boolean reject(StructuralRows.Row... rows){return StructuralRows.capture(rows)==null;}
    public static void main(String[] args) {
        StructuralRows.Mapping ordinary=StructuralRows.capture(new StructuralRows.Row[]{nav("Menu"),nav("Help"),back()});
        yes(ordinary!=null&&ordinary.hit(1)==1&&ordinary.hit(2)==2&&ordinary.hit(3)==0);
        StructuralRows.Mapping searchable=StructuralRows.capture(new StructuralRows.Row[]{nav("Help"),nav("Menu"),search(),back()});
        yes(searchable!=null&&searchable.codes()[0]==8&&searchable.codes()[1]==1&&searchable.hit(3)==0);
        yes(reject(nav("Menu"),nav("Help"),new StructuralRows.Row("back","Eén scherm terug",false,false)));
        yes(reject(nav("Menu"),back(),nav("Help")));
        yes(reject(nav("Menu"),nav("Help"),search(),search(),back()));
        yes(reject(nav("Menu"),nav("Help"),back(),back()));
        yes(reject(nav("Menu"),nav("Menu"),back()));
        yes(reject(nav("Menu"),nav("Home"),back())); // closed codebook
        yes(reject(nav("Menu"),new StructuralRows.Row("nav","Help",false,false),back()));
        yes(reject(nav("Menu"),nav("Help"),new StructuralRows.Row("input","Zoeken",false,false),back()));
        yes(reject(nav("Menu"),nav("Help"),new StructuralRows.Row("app","Other app",false,true),back()));
        yes(reject(nav("Menu"),nav("Help"))); // incomplete ordinary 10.6 frame
        yes(reject(nav("Menu"),nav("Help"),back(),search()));
        int[] copy=ordinary.codes();copy[0]=16;
        yes(ordinary.codes()[0]==1);
        System.out.println(checked+" structural row checks passed");
    }
}
