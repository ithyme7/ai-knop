package nl.lokaal.aiknop;

import java.util.*;
import java.util.regex.*;

/** A generated task. The expected tuple never crosses the model link. */
final class ReadingPuzzle {
    static final String[][] TOPICS={
        {"routes","reistijd in minuten","afstand in km"},
        {"werkplaatsen","huurtarief in euro","aantal werkbanken"},
        {"tochten","aantal hoogtemeters","duur in minuten"},
        {"pakketten","aantal onderdelen","gewicht in kg"},
        {"cursussen","lesduur in minuten","groepsgrootte"},
        {"optredens","speelduur in minuten","zaalnummer"},
        {"opslagsystemen","capaciteit in GB","gewicht in kg"},
        {"ateliers","oppervlakte in m2","aantal ramen"}
    };
    static final int SIZE=4;
    final int topic,limit,pages,rank;
    final boolean maximum,atLeast,compact;
    final int[][] rows;
    final String goal;
    final int[] answer;
    final String[] titles;
    ReadingPuzzle(Random r){
        topic=r.nextInt(TOPICS.length);
        pages=3+r.nextInt(4);
        titles=TOPICS[topic];
        int n=pages*SIZE;
        maximum=r.nextBoolean();atLeast=r.nextBoolean();
        limit=10+r.nextInt(35);
        rank=r.nextBoolean()?1:2;
        rows=new int[n][3];
        Set<Integer> codes=new HashSet<>(),values=new HashSet<>();
        for(int i=0;i<n;i++){
            int id,value;
            do{id=100+r.nextInt(900);}while(!codes.add(id));
            do{value=25+r.nextInt(165);}while(!values.add(value));
            // Include the boundary and both eligible and excluded entries.
            int delta=i==0?0:i%3==1?1+r.nextInt(8):i%3==2?-1-r.nextInt(8):r.nextInt(17)-8;
            rows[i]=new int[]{id,value,limit+delta};
        }
        Collections.shuffle(Arrays.asList(rows),r);
        List<int[]> eligible=new ArrayList<>();
        for(int[] row:rows)if(atLeast?row[2]>=limit:row[2]<=limit)eligible.add(row);
        Collections.sort(eligible,(a,b)->maximum?b[1]-a[1]:a[1]-b[1]);
        int[] best=eligible.get(rank-1);
        answer=new int[]{best[0],best[1],eligible.size()};
        compact=r.nextBoolean();
        goal="Vergelijk de "+titles[0]+" op alle "+pages+" pagina’s. De grens voor de kolom ‘"+
             titles[2]+"’ is "+(atLeast?"minstens ":"hoogstens ")+limit+
             ". Rangschik wat voldoet op ‘"+titles[1]+"’, "+(maximum?"hoog naar laag":"laag naar hoog")+
             ". Geef van nummer "+rank+" in de ranglijst het ID en de waarde van ‘"+titles[1]+
             "’, daarna het totale aantal dat aan de grens voldoet. "+
             (compact?"Antwoord met alleen deze drie getallen in die volgorde.":"Gebruik drie getallen in die volgorde als volledig antwoord.");
    }
    static int[] numbers(String raw){
        if(raw==null||raw.length()>180)return new int[0];
        Matcher m=Pattern.compile("[0-9]+").matcher(raw);
        int[] tuple=new int[3];int i=0;
        while(m.find()){
            if(i==3||m.group().length()>3)return new int[0];
            tuple[i++]=Integer.parseInt(m.group());
        }
        return i==3?tuple:new int[0];
    }
    static boolean format(String text){
        return text!=null&&text.trim().matches("[0-9]{3}(?:[ ,|;/\\n]+[0-9]{1,3}){2}[.]?");
    }
}
