package nl.lokaal.aiknop;

/** Pure mapping for 10.6's structural menu rows. No Android types or text retained. */
final class StructuralRows {
    private static final String[] LABELS={"","Menu","Meer opties","Overzicht","Bibliotheek","Collecties",
        "Ontdekken","Verkennen","Help","Informatie","Info","Overview","Explore","Library","Bekijk alles","Meer","Kaart"};
    static int code(String value) {
        if(value==null||value.isEmpty())return 0;
        for(int i=1;i<LABELS.length;i++)if(LABELS[i].equals(value))return i;
        return 0;
    }
    static String label(int code){return code>=1&&code<LABELS.length?LABELS[code]:"";}
    static final class Row {
        final String type,label;
        final boolean actualUniqueNav,knownSynthetic;
        Row(String type,String label,boolean actualUniqueNav,boolean knownSynthetic){
            this.type=type;this.label=label;this.actualUniqueNav=actualUniqueNav;this.knownSynthetic=knownSynthetic;
        }
    }
    static final class Mapping {
        private final int[] codes,hitIndices;
        private Mapping(int[] codes,int[] hitIndices){this.codes=codes;this.hitIndices=hitIndices;}
        int[] codes(){return codes.clone();}
        int hit(int codeIndex){return codeIndex>=1&&codeIndex<=hitIndices.length?hitIndices[codeIndex-1]:0;}
    }
    static Mapping capture(Row[] rows) {
        // LiveScreen.lookaheadMenu requires hits.size()<20. Only its known,
        // generated trailing Back/Search rows may be omitted from nav masks.
        if(rows==null||rows.length<2||rows.length>=20)return null;
        int[] codes=new int[16],indices=new int[16];
        int n=0,mask=0;boolean back=false,search=false,synthetic=false;
        for(int i=0;i<rows.length;i++){
            Row r=rows[i];if(r==null)return null;
            if("nav".equals(r.type)){
                int c=code(r.label);
                if(synthetic||!r.actualUniqueNav||r.knownSynthetic||c==0||n==16||(mask&(1<<(c-1)))!=0)return null;
                mask|=1<<(c-1);codes[n]=c;indices[n++]=i+1;
            }else{
                if(!r.knownSynthetic||r.actualUniqueNav)return null;
                if("search".equals(r.type)&&"Zoeken in deze app".equals(r.label)&&!search&&!back)search=true;
                else if("back".equals(r.type)&&"Eén scherm terug".equals(r.label)&&!back)back=true;
                else return null;
                synthetic=true;
            }
        }
        if(n<2||!back)return null; // 10.6 adds Back for every ordinary plain task
        return new Mapping(java.util.Arrays.copyOf(codes,n),java.util.Arrays.copyOf(indices,n));
    }
}
