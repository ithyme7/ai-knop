package nl.lokaal.aiknop;
public class TestPicture {
    static int n;
    static void ok(boolean b){if(!b)throw new AssertionError("picture "+n);n++;}
    public static void main(String[] args){
        if(args.length>0){
            String topic=PhotoRequest.topic(args[0]);
            if(topic==null)throw new AssertionError("unmatched");
            System.out.print(topic);return;
        }
        for(String s:new String[]{"zoek een schilderij op van vincent van gogh","zoek een schilderij van vincent van gogh op",
            "Live, zoek een schilderij van vincent van gogh.","kan je een schilderij van vincent van gogh opzoeken?",
            "laat me een mooi schilderij van vincent van gogh zien","toon een schilderij door vincent van gogh"})
            ok("schilderij van vincent van gogh".equals(PhotoRequest.topic(s)));
        ok("kunstwerk van Claude Monet".equals(PhotoRequest.topic("vind een kunstwerk van Claude Monet")));
        ok("tekening van Rembrandt".equals(PhotoRequest.topic("zoek een tekening op van Rembrandt")));
        ok("appelboom".equals(PhotoRequest.topic("zoek een foto op van een appelboom")));
        for(String s:new String[]{"zoek een schilderij van mijn broer","zoek een schilderij op van een album","zoek in mijn galerij naar een schilderij van Monet","zoek een schilderij van Monet en deel het","zoek een schilderij van Monet en open WhatsApp","zoek een schilderij van Monet en stuur naar Tim","zoek een schilderij op van https://test","zoek een schilderij van Monet in Chrome"})
            ok(PhotoRequest.topic(s)==null);
        ok(PhotoRequest.another("nog een"));ok(!PhotoRequest.another("nog een en verstuur"));
        ok(PhotoRequest.link("cleveland","1958.31").equals("https://www.clevelandart.org/art/1958.31"));
        for(String s:new String[]{"1980.2/../test","1980.6#ref","0000.1","1958.31?redirect=x"})
            try{PhotoRequest.link("cleveland",s);throw new AssertionError();}catch(IllegalArgumentException good){n++;}
        ok(BrowserSearch.action("com.android.chrome","SEARCH").equals("android.intent.action.WEB_SEARCH"));
        ok(BrowserSearch.action("com.example.chrome","SEARCH").equals("SEARCH"));
        Phone.Entry chrome=new Phone.Entry("Chrome","Chrome","com.android.chrome","Main");
        LiveFast f=LiveFast.parse("zoek in Chrome naar Vincent van Gogh",chrome);
        ok(f!=null&&"Vincent van Gogh".equalsIgnoreCase(f.query));
        System.out.println("OK "+n+" public art, search, privacy, source and browser checks");
    }
}
