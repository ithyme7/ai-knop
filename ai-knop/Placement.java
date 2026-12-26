package nl.lokaal.aiknop;
final class Placement {
 static int limit(int wanted,int screen,int size) {
  return Math.max(0,Math.min(wanted,screen-size));
 }
 static String message(boolean allowed,boolean running,String failure){
  if(!allowed)return "Nog geen toestemming • Kies AI-knop in de lijst en ga terug.";
  if(running)return "Knop actief • Houd ingedrukt om hem te sluiten.";
  if(failure!=null)return "Knop starten mislukt ("+failure+"). Probeer opnieuw of gebruik het snelpaneel.";
  return "Knop uit • Toestemming verleend";
 }
}
