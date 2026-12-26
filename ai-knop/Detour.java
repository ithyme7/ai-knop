package nl.lokaal.aiknop;

/** Navigation exercise with no access to apps or to the model. The first
 * plausible choice in the second menu cannot advance the screen. */
final class Detour {
    private final String entrance;
    private final int variant;
    private String failed="",working="";
    private int page;
    Detour(int v){
        if(v<0||v>=6)throw new IllegalArgumentException();
        variant=v;entrance=v%2==0?"Menu":"Meer opties";
    }
    int page(){return page;}
    String[] choices(){
        String[] source=page==0?new String[]{entrance,"Bibliotheek","Geschiedenis"}:
            page==1?new String[]{"Weergave","Instellingen","Geschiedenis"}:
                    new String[]{"Thema","Taal","Info"};
        String[] result=new String[3];
        for(int i=0;i<3;i++)result[i]=source[(i+page+variant)%3];
        return result;
    }
    boolean accepts(String label){
        if(page==0)return entrance.equals(label);
        return page==1&&!failed.equals(label)&&("Weergave".equals(label)||"Instellingen".equals(label));
    }
    void choose(String label){
        if(!accepts(label))return;
        if(page==0)page=1;
        else if(failed.isEmpty())failed=label;
        else{working=label;page=2;}
    }
    String summary(){
        return page==2?entrance+" → "+failed+" deed niets → "+working+" → Thema. ":"";
    }
}
