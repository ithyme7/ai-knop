package nl.lokaal.aiknop;
final class StatusWriteTest {
    private static int checks;
    static void must(boolean v){checks++;if(!v)throw new AssertionError("status write control "+checks);}
    public static void main(String[] args){
        String[] wanted={null,"","Kijken","Controle","Live","LOG · LIVE","LIVE","α","α ","Stop","Gestopt"};
        CharSequence[] current={null,"","Kijken","Controle","Live","LOG · LIVE","LIVE","α","α ","Stop","Gestopt",new StringBuilder("Kijken"),new StringBuffer("Controle")};
        for(boolean enabled:new boolean[]{false,true})for(CharSequence a:current)for(String b:wanted){
            boolean expected=!(enabled&&a instanceof String&&b!=null&&b.equals(a));
            must(StatusWrite.needed(enabled,a,b)==expected);
        }
        // Unchanged status text and a changed accessibility description are independent.
        must(!StatusWrite.needed(true,"Kijken","Kijken"));
        must(StatusWrite.needed(true,"wrong description","correct description"));
        // Reading actual widget state after layout; do not retain a stale cache.
        must(StatusWrite.needed(true,"","Kijken"));
        must(StatusWrite.needed(false,"Kijken","Kijken"));
        System.out.println("idempotent status controls passed: "+checks);
    }
}
