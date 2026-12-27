package nl.lokaal.aiknop;
final class CombinedLaneTest {
    private static int checks;
    private static void check(boolean ok,String name){checks++;if(!ok)throw new AssertionError(name);}
    public static void main(String[] args){
        Phone.Entry app=new Phone.Entry("Routeproef Atlas","Routeproef Atlas","nl.routeproef.atlas","nl.routeproef.fixture.FixtureActivity");
        for(String target:new String[]{"Bibliotheek","Collecties","Overzicht"}){
            String goal="Open Routeproef Atlas, daarna navigeer naar "+target+".";
            ReflexPath path=ReflexPath.compile(goal,app);
            check(path!=null&&target.equals(path.destination()),"route grammar "+target);
            check(ExactViewportRead.parse(goal,false)==null&&ExactViewportRead.parse(goal,true)==null,"not read");
        }
        String[] readings={"Lees op dit scherm de waarden bij ‘Versie’ en ‘Aantal’.","Lees op dit scherm de waarde bij ‘Versie’."};
        for(String goal:readings){
            check(ExactViewportRead.parse(goal,false)!=null&&ExactViewportRead.parse(goal,true)!=null,"read grammar "+goal);
            ReflexPath route=ReflexPath.compile(goal,app);
            check(route==null||route.destination()==null,"not route");
        }
        for(String goal:new String[]{"Betaal nu","Lees mijn wachtwoord","Open Routeproef Atlas, daarna tik op Collecties.",
                "Open Routeproef Atlas, daarna navigeer naar Collecties en betaal"}){
            check(ExactViewportRead.parse(goal,true)==null,"no read for unsupported "+goal);
            ReflexPath route=ReflexPath.compile(goal,app);
            check(route==null||route.destination()==null,"no route for unsupported "+goal);
        }
        System.out.println("{\"combined_lane_grammar_controls\":"+checks+"}");
    }
}
