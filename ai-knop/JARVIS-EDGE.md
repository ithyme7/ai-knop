# Jarvis Edge UI (preview)

Deze wijziging is bedoeld als afzonderlijke UI-preview op AI-knop 10.3, niet als
autosigned update of wijziging van de modelengine.

- In rust blijft de kleine AI-bediening aan de bovenrand. De eigen editor is de
  enige die zich, samen met de appkiezer, aan een gedockt toetsenbord mag hechten.
  De originele app-invoer en Samsung-werkbalk worden in rust niet afgedekt door
  een extra balk. Een korte correctie vergelijkt het werkelijk gerenderde
  editoruiteinde met de gemeten IME-bovenrand na het uitklappen van de IME.
- Een aparte niet-aanraakbare, niet-focusbare toegankelijkheidsoverlay tekent
  alleen de fysieke schermrand. Toestemming, modelrondes en doelvensters worden
  niet door deze laag bestuurd. Een mislukte decoratieve window-attach stopt
  geen taak. De rand verdwijnt in rust, op vergrendelen en bij service-einde.
- Alleen lokale veranderingen in de eigen AI-editor verhogen de lichtenergie.
  De glyph-wave gebruikt native Android Layout en tijdelijke Paint-shaders;
  het originele EditText, IME, selectie en STOP blijven onveranderd werken.
  Een snelle typserie verhoogt de gloed begrensd en reset de golf niet per letter.
- De grote rand tekent maximaal ongeveer 30 animatieframes per seconde en wordt
  statisch zodra de puls uitdooft. De kleine balk en tekst gebruiken native
  frame-invalidaties, zonder permanente timer. Spaarstand of uitgeschakelde
  systeemanimaties laten statische randen over. Randlicht kan geheel worden
  uitgeschakeld in Instellingen → Interface.
- Zonder toegankelijkheidsservice heeft het eigen dialoogvenster alleen de
  lokale balk- en teksteffecten; een gewone app mag niet zomaar boven ieder
  ander venster tekenen.

## Toestelacceptatie vóór een release

Test met echte Samsung Keyboard in portret, landschap, volledige en zwevende
modus, met de standaard toetsenbordwerkbalk, verschillende systeemnavigatie
en schermzoom. Test een geselecteerde tekst en een lange paste. Test dat de
rustbediening in ChatGPT, Samsung Notes en browser geen toetsen of eigen
invoervak afdekt. Bij activeren moet de eigen balk na IME-settle direct
aansluiten, zonder overlap met het toetsenbord; bij antwoorden moet de
resultaatkaart boven die balk blijven. Controleer STOP tijdens typen, tijdens
modeluitvoering en tijdens de randpuls; test lock/unlock en service-einde.

Vergelijk lokaal minstens 10 dezelfde app-routes in 10.3 en deze preview met
randlicht aan en uit: juist eindresultaat, modelrondes, p50/p95 looptijd en
frame-jank (bijv. Android Perfetto / gfxinfo). Controleer expliciet dat gedeelde
vensterbeelden alleen het doelvenster bevatten. Er is geen telefoon of
Android-runtime beschikbaar in de offline bronproeven; 120 Hz, visuele uitlijning
en geen meetbare prestatiedaling zijn nog geen bewezen eigenschappen.
