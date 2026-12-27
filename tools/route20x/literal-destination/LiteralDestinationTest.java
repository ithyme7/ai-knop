package nl.lokaal.aiknop;
public final class LiteralDestinationTest {
    private static int checks;
    static void check(boolean b){if(!b)throw new AssertionError("check "+checks);checks++;}
    public static void main(String[] args){
        String app="Routeproef Atlas";
        String[] opens={"Open","Vind en open"};
        String[] titles={"Bibliotheek 292-0","Collectie 349-1","Onderwerpen 510-2","Details 559-3","Dossier 503-23","Archiëf Noord","Map A-12"};
        String[][] quotes={{"‘","’"},{"\"","\""},{"'","'"}};
        for(String verb:opens)for(String title:titles)for(String[] q:quotes){
            String goal=verb+" "+q[0]+title+q[1]+" in "+app+".";
            LiteralDestination.Request r=LiteralDestination.parse(goal,app);check(r!=null&&r.title.equals(title));
            for(String bad:new String[]{goal+" daarna verstuur",goal+" ",goal.replace("Atlas","Kompas"),goal.replace(q[1]+" in",q[1]+" en open X in"),goal.replace(title,title+" zonder 2")})
                check(LiteralDestination.parse(bad,app)==null);
            for(int mask=0;mask<64;mask++){
                boolean passive=(mask&1)!=0,source=(mask&2)!=0,exact=(mask&4)!=0,duplicate=(mask&8)!=0,foreign=(mask&16)!=0,desc=(mask&32)!=0;
                LiteralDestination.Frame<String> f=new LiteralDestination.Frame<>(r);
                f.see("Other heading","",false,null);
                f.see(exact?title:" "+title,""+(desc?"other":""),passive,source?"node":null);
                if(duplicate)f.see(title,"",true,"other-node");
                if(foreign)f.invalidate();
                check((f.proof()!=null)==(passive&&source&&exact&&!duplicate&&!foreign&&!desc));
            }
            LiteralDestination.Frame<String> f=new LiteralDestination.Frame<>(r);f.see(title,"",true,"node");
            f.see(new String(new char[257]).replace((char)0, 'A'),"",false,null);check(f.proof()==null);
        }
        for(String bad:new String[]{"Open ‘Verwijderen’ in Routeproef Atlas.","Open ‘Routeproef Atlas’ in Routeproef Atlas.","Open ‘Dossier 123-4’ in Routeproef Atlas en Kompas.","Open Dossier 123-4 in Routeproef Atlas.","Open ‘Dossier 123-4’ in Routeproef Atlas?","Open ‘Dossier 123-4’ in Routeproef Atlas. Stuur bericht.","Open ‘Dossier: 123’ in Routeproef Atlas.","Open ‘Dossier 123-4’ in Routeproef Atlas zonder te openen.","Open ‘Dossier 123-4’ in Routeproef Atlas. STOP"})
            check(LiteralDestination.parse(bad,app)==null);
        for(long a=-1;a<=2;a++)for(long b=-1;b<=2;b++)for(long c=-1;c<=2;c++)
         for(int d=-1;d<=2;d++)for(int e=-1;e<=2;e++)for(int f=-1;f<=2;f++)
          for(long g=-1;g<=2;g++)for(long h=-1;h<=2;h++)for(long i=-1;i<=2;i++)
            check(LiteralDestination.same(a,b,c,d,e,f,g,h,i)==(a>=0&&a==b&&b==c&&d>=0&&d==e&&e==f&&g>=0&&g==h&&h==i));
        System.out.println("Literal destination checks: "+checks);
    }
}
