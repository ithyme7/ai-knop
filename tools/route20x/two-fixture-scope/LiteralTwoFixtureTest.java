package nl.lokaal.aiknop;
final class LiteralTwoFixtureTest {
    private static final String A="nl.routeproef.atlas",B="nl.routeproef.kompas",AL="Routeproef Atlas",BL="Routeproef Kompas";
    private static int checks;
    static void must(boolean v){checks++;if(!v)throw new AssertionError("two fixture control "+checks);}
    static void checkMemory(LiteralFixtureNames.Tokens tokens){
        Object a=tokens.forFixture(A,true),b=tokens.forFixture(B,true),owner=new Object();
        LiteralPrefixMemory m=new LiteralPrefixMemory(true);
        long now=1000,rev=1;
        LiteralPrefixMemory.Fingerprint home=m.scene("exact same shape"),list=m.scene("list"),terminal=m.scene("terminal");
        LiteralPrefixMemory.Session s=m.begin(a,rev,owner,"same goal",++now,true);
        must(s!=null&&m.observe(s,owner,a,rev,home,++now,true));
        must(m.accepted(s,owner,a,rev,null,home,"Menu",++now,true));
        must(m.observe(s,owner,a,rev,list,++now,true));
        must(m.namedAccepted(s,owner,a,rev,list,++now,true));
        must(m.publish(s,owner,a,rev,terminal,++now,true,true)&&m.size()==1);
        s=m.begin(a,rev,owner,"same goal",++now,true);
        must(m.observe(s,owner,a,rev,home,++now,true));
        LiteralPrefixMemory.Offer old=m.propose(s,owner,a,rev,home,++now,true);
        must(old!=null);
        Object otherOwner=new Object();
        LiteralPrefixMemory.Session bs=m.begin(b,rev,otherOwner,"same goal",++now,true);
        must(bs!=null&&m.size()==0);
        must(m.observe(bs,otherOwner,b,rev,home,++now,true));
        must(m.propose(bs,otherOwner,b,rev,home,++now,true)==null);
        // Old exact offer/owner cannot cross the signed fixture scope.
        must(!m.claim(s,owner,b,rev,old,home,++now,true));
        must(m.accepted(bs,otherOwner,b,rev,null,home,"Bibliotheek",++now,true));
        must(m.observe(bs,otherOwner,b,rev,list,++now,true));
        must(m.namedAccepted(bs,otherOwner,b,rev,list,++now,true));
        must(m.publish(bs,otherOwner,b,rev,terminal,++now,true,true)&&m.size()==1);
        s=m.begin(a,rev,owner,"same goal",++now,true);
        must(s!=null&&m.size()==0&&m.observe(s,owner,a,rev,home,++now,true));
        must(m.propose(s,owner,a,rev,home,++now,true)==null);
        m.abort(s);
        must(m.begin(tokens.forFixture(A,false),rev,owner,"same goal",++now,true)==null&&m.size()==0);
    }
    public static void main(String[] args){
        String[] pkgs={A,B,null,"","nl.routeproef.atlas.clone","NL.ROUTEPROEF.ATLAS","nl.lokaal.aiknop"};
        String[] labels={AL,BL,null,"","routeproef atlas","Routeproef Atlas ","Atlas"};
        for(String current:pkgs)for(String selected:pkgs)for(String label:labels)for(String name:labels){
            boolean expected=(A.equals(current)&&A.equals(selected)&&AL.equals(label)&&AL.equals(name))||
                (B.equals(current)&&B.equals(selected)&&BL.equals(label)&&BL.equals(name));
            must(LiteralFixtureNames.selected(current,selected,label,name)==expected);
        }
        LiteralFixtureNames.Tokens tokens=new LiteralFixtureNames.Tokens();
        Object a=tokens.forFixture(A,true),b=tokens.forFixture(B,true);
        must(a!=null&&b!=null&&a!=b&&a==tokens.forFixture(A,true)&&b==tokens.forFixture(B,true));
        for(String pkg:pkgs)must(tokens.forFixture(pkg,false)==null);
        for(String pkg:pkgs)must((tokens.forFixture(pkg,true)!=null)==(A.equals(pkg)||B.equals(pkg)));
        StudyInstallIdentity i=new StudyInstallIdentity();
        StudyInstallIdentity.Stamp sa=new StudyInstallIdentity.Stamp(1,10001,10,10,1,"/test/a"),
            sb=new StudyInstallIdentity.Stamp(1,10002,11,11,1,"/test/b");
        must(i.accept(LiteralFixtureNames.fixture(A),sa)&&i.accept(LiteralFixtureNames.fixture(B),sb));
        must(!i.accept(LiteralFixtureNames.fixture(A),sb)&&!i.accept(LiteralFixtureNames.fixture(A),sa));
        must(i.accept(LiteralFixtureNames.fixture(B),sb)); // independent installation refusal
        checkMemory(tokens);
        System.out.println("two fixture scope controls passed: "+checks);
    }
}
