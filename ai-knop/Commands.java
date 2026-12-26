package nl.lokaal.aiknop;
import java.util.Locale;
final class Commands {
 static String parse(String phrase) {
  String q=phrase.trim().toLowerCase(Locale.ROOT).replaceAll("[.!?]+$","").replaceFirst("^(open|start|toon) (de |het )?","");
  switch(q) {
   case "chat gpt": case "chatgpt": case "assistent": return "chat";
   case "schermhulp": case "scherm hulp": case "screenshot": case "schermopname": case "video": return "pick";
   case "camera": case "foto": return "camera";
   case "instellingen": return "settings";
   case "wifi": case "wi-fi": case "internet": return "wifi";
   case "bluetooth": return "bluetooth";
   case "volume": return "volume";
   case "geluid": return "sound";
   case "helderheid": case "beeldscherm": return "display";
   case "appbeheer": return "appsettings";
   case "locatie": return "location";
   case "meldingen": return "notifications";
   case "vliegtuigstand": return "airplane";
   case "opslag": return "storage";
   case "batterij": return "battery";
   case "datum": case "datum en tijd": return "date";
   case "rekenmachine": case "calculator": return "calc";
   case "agenda": case "kalender": return "calendar";
   case "startscherm": case "naar huis": return "home";
   case "termux": case "terminal": return "termux";
   case "stop knop": case "knop uit": return "stop";
   default: return "";
  }
 }
}
