package nl.lokaal.aiknop;
class Check {
 public static void main(String[] args) {
 String[][] cases={{"schermhulp","pick"},{"Open scherm hulp","pick"},{"Video","pick"},{"screenshot","pick"},{"schermopname","pick"},{"geen video",""},{"Open de camera.","camera"},{"Chat GPT","chat"},{"start de rekenmachine","calc"},{"Agenda","calendar"},{"Wi-Fi","wifi"},{"Bluetooth","bluetooth"},{"Instellingen","settings"},{"startscherm","home"},{"Terminal","termux"},{"knop uit","stop"},{"open mijn berichten",""},{"",""},{"geen camera",""}};
 for(String[] pair:cases) if(!pair[1].equals(Commands.parse(pair[0])))throw new AssertionError(pair[0]);
 System.out.println(cases.length+" OK");
 }
}
