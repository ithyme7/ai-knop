package nl.lokaal.aiknop;
import java.util.*;
public final class LiteralEntryTest {
    private static int checks;
    static void check(boolean b){if(!b)throw new AssertionError("check "+checks);checks++;}
    static Phone.Entry app(String name,String pkg,String cls){return new Phone.Entry(name,name,pkg,cls);}
    public static void main(String[] args){
        String label="Routeproef Atlas";
        Phone.Entry a=app(label,"nl.routeproef.atlas","A"),b=app("Routeproef Kompas","nl.routeproef.kompas","B");
        List<Phone.Entry> catalog=Arrays.asList(a,b);
        String[] opens={"Open","open","Vind en open","vind en open"};
        String[] titles={"Bibliotheek 292-0","Collectie 349-1","Onderwerpen 510-2","Details 559-3","Dossier 503-23","Archiëf Noord","Map A-12"};
        String[][] quotes={{"‘","’"},{"\"","\""},{"'","'"}};
        for(String verb:opens)for(String title:titles)for(String[] q:quotes){
            String goal=verb+" "+q[0]+title+q[1]+" in "+label+".";
            check(label.equals(LiteralDestination.namedApp(goal)));check(LiteralDestination.resolve(goal,catalog)==a);
            check(LiteralDestination.resolve(goal,Arrays.asList(b,a))==a);
            check(LiteralDestination.resolve(goal,Collections.singletonList(b))==null);
            check(LiteralDestination.resolve(goal,Arrays.asList(a,app("Routeproef  Atlas","nl.test.another","C")))==null);
            check(LiteralDestination.resolve(goal,Arrays.asList(a,app("Other launcher",a.pkg,"D")))==null);
            check(LiteralDestination.resolve(goal,Arrays.asList(a,app(label,"nl.test.another","E")))==null);
            check(LiteralDestination.resolve(goal,Arrays.asList(a,null))==null);
            check(LiteralDestination.resolve(goal.replace(label,label.toLowerCase(Locale.ROOT)),catalog)==null);
            check(LiteralDestination.resolve(goal+" daarna open iets",catalog)==null);
            check(LiteralDestination.resolve(goal.replace(title,"Routeproef Kompas archief"),catalog)==null);
            // Same original grants, not an implied override of user settings.
            DirectAccess access=new DirectAccess();List<Phone.Entry> selection=Collections.singletonList(a);
            check(!access.allows(goal,selection,catalog,b.pkg,false,false));
            check(access.allows(goal,selection,catalog,b.pkg,true,false));
            access.remember(new Phone.Entry[]{a});check(access.allows(goal,selection,catalog,b.pkg,false,false));
            check(!access.allows(goal,Collections.singletonList(b),catalog,b.pkg,true,false));
        }
        for(int mask=0;mask<1024;mask++){
            boolean[] f=new boolean[10];for(int i=0;i<10;i++)f[i]=(mask&(1<<i))!=0;
            check(LiteralDestination.fresh(f[0],f[1],f[2],f[3],f[4],f[5],f[6],f[7],f[8],f[9])==(mask==63));
        }
        for(String bad:new String[]{"Open ‘Dossier 123-4’ in com.termux.","Open ‘Dossier 123-4’ in AI-knop.","Open ‘Dossier 123-4’ in Routeproef Atlas zonder toestemming.","Open ‘Dossier 123-4’ in onbekend.","Open Dossier 123-4 in Routeproef Atlas."})
            check(LiteralDestination.resolve(bad,Arrays.asList(a,b,app("com.termux","com.termux","Shell"),app("AI-knop","nl.lokaal.aiknop","Main")))==null);
        System.out.println("Literal entry checks: "+checks);
    }
}
