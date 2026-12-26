package nl.lokaal.aiknop;
import java.io.*;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;

public final class TestNotes {
    static void ok(boolean b){if(!b)throw new AssertionError();}
    public static void main(String[] args)throws Exception{
        for(String s:new String[]{"schrijf een essay van 20k woorden zo snel mogelijk op mn toetsenbord in notities",
            "Kan je in Samsung Notes een verslag over de maan schrijven?", "Maak een notitie met de titel Pauze",
            "Schrijf in Notities een recensie van een boek","Zet een verhaal van 20.000 woorden in Samsung Notities"})
            ok(NoteRequest.accepts(s));
        for(String s:new String[]{"Open Notities","Typ: schrijf een verslag in Notities","Hoe maak ik een notitie?",
            "Zet een wachtwoord in Notities", "Verwijder een notitie","schrijf iets in WhatsApp",
            "Maak geen notitie","Schrijf een essay","Schrijf een notitie en stuur deze door","Schrijf in mijn bestaande notitie"})
            ok(!NoteRequest.accepts(s));
        for(String s:new String[]{"Lees de route in Maps en schrijf de reistijd in Notities.",
            "Vergelijk Maps en Chrome en noteer de uitkomst in Notities",
            "Open Chrome, lees de pagina en maak een notitie met de titel.",
            "Lees dit scherm en schrijf in Notities wat het onderwerp is.",
            "Zoek de prijs in Chrome. Zet het resultaat in Notities."})
            ok(NoteRequest.needsScreen(s)&&!NoteRequest.accepts(s));
        for(String s:new String[]{"Open Notities en schrijf een kort gedicht over de lente.",
            "Maak een notitie met een verhaal over Apps", "Schrijf in Notities een recensie van een boek",
            "Schrijf in Notities een uitleg over hoe ik in Maps kan zoeken.",
            "Schrijf een essay van 20k woorden over het heelal in Notities"})
            ok(!NoteRequest.needsScreen(s)&&NoteRequest.accepts(s));
        for(byte[] b:new byte[][]{{},new byte[320001],{65,0,66},{(byte)0xcf},"x\u202e".getBytes(StandardCharsets.UTF_8)}){
            try{NoteRequest.decode(b);throw new AssertionError();}
            catch(IllegalArgumentException|java.nio.charset.CharacterCodingException expected){}
        }
        if(args.length>0){
            String text=NoteRequest.decode(Files.readAllBytes(Paths.get(args[0])));
            ok(text.split("\\s+").length==20000&&text.startsWith("Deel1 ")&&text.contains("Deel22 "));
            ok(text.endsWith("café.")&&text.contains("\n\n"));
        }
        System.out.println("OK Notes request, UTF-8, direct destination and limits");
    }
}
