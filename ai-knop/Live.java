package nl.lokaal.aiknop;
import java.util.*;
import java.util.regex.*;

/** The authority for a live task stays on the phone. A model reply refers
 * to a numbered option in one observation, never to an Android component. */
final class Live {
    static final int MAX_TURNS=18, MAX_ACTIONS=12, MAX_OPTIONS=32;
    static final int TASK_ACTIONS=100000;
    static final int MAX_GOAL=Brief.MAX;
    // Include observations, retries and final verification even after the
    // last permitted action. This remains inside the link sequence space.
    static final int TASK_TURNS=(TASK_ACTIONS+1)*8;
    static final String BLANK="Ik zie nog geen bruikbare knoppen. Je kunt dit venster met beeld opnieuw bekijken.";
    static final String BLANK_WATCH="Ik zie nog geen bruikbare knoppen. Je kunt met beeld laten meekijken.";
    static final long LIMIT_MS=180000, ANSWER_AGE=27000;
    static final String COLOR_GOAL="Tik op elk van de eerste twee schermen op de knop met een felgroene achtergrond. Kies de optie met precies die knoptekst. Stop zodra Meer opties zichtbaar is.";
    static final String DEMO_GOAL="Open de Bibliotheek en ga daar naar Collecties. Stop zodra je de knop Meer opties ziet.";
    static final String DETOUR_GOAL="Ik wil het uiterlijk van deze app aanpassen. Breng me naar de plek voor kleurinstellingen. Stop zodra je de knop Thema ziet.";
    private static final Pattern SENSITIVE_APP=Pattern.compile("(?iu)bank|wallet|financ|crypto|paypal|klarna|revolut|authenticat|password|passkey|bitwarden|keepass|1password|keychain|securefolder|keyguard|installe?r|permission|samsungpay|googlepay|\\.pay\\b|\\bpay\\b|[.]settings\\b|systemui|[.]packageinstaller|[.]vending\\b|termux|\\btoegang\\b|\\bdigid\\b|belastingdienst|\\bideal\\b|\\btikkie\\b|dialer|incallui|emergency|key(board|pad)|inputmethod");
    private static final Pattern PRIVATE=Pattern.compile("(?iu)\\b(wachtwoor\\w*|password\\w*|pincode\\w*|inlogge\\w*|log in|log ?in|sign ?in|verification code|verificatiecode|beveiligingscode|herstelzin|herstelwoord\\w*|herstelsleutel|recovery phrase|seed phrase|priv[eé]sleutel|private key|cvv|creditcard|bankpas|rekeningnummer|saldo|betaling\\w*|transactie\\w*|afrekenen|pay now|toegang (geven|toestaan)|machtiging\\w*|two.factor|sms.code|bankieren|bevestig je identiteit)\\b");
    private static final Pattern RISK=Pattern.compile("(?iu)\\b(?:betaa?l\\w*|koop\\w*|kopen|bestel\\w*|overma\\w*|maak over|geld|miljoen|stort\\w*|bevestig\\w*|factuur|wallet|bank\\w*|accept\\w*|akkoord|accepteren|toesta\\w*|verwijder\\w*|wis|wissen|gewist|reset\\w*|abonne\\w*|volg|volgen|ontvolg\\w*|aanmeld\\w*|afmeld\\w*|log\\s?in|uitloggen|verzend\\w*|verstuur\\w*|stuur\\w*|plaats|plaatsen|publiceer\\w*|deel|delen|bel|bellen|bestanden wissen|installeer\\w*|install\\w*|opzeg\\w*|onderteken\\w*|blokk\\w*|deblokkeer\\w*|send|pay\\w*|purchase|checkout|confirm\\w*|delete|remove|destroy|allow|agree|accept|subscribe|follow|share|submit|post|buy|grant|unlink|sign|log out|invite|join|download|start trial|call|upload|save|opslaan|boek|boeken|boekings\\w*|reserveer\\w*)\\b|[\\p{Sc}]|\\d{7,}|@|https?://|\\bIBAN\\b");
    private static final Set<String> NAV=new HashSet<>(Arrays.asList(
      "Zoeken","Zoek","Menu","Meer opties","Startpagina","Home","Overzicht","Bibliotheek","Collecties",
      "Ontdekken","Verkennen","Help","Informatie","Info","Details","Filters","Weergave","Tabbladen",
      "Vandaag","Week","Maand","Kaart","Search","Overview","Explore","Library","Help","Info",
      "Taal","Instellingen","Thema","Settings","Bekijk alles","Alles","Alle","Meer","Geschiedenis","Proefknop",
      "Afspelen","Pauzeren","Pauze","Hervatten","Volledig scherm","Play","Pause","Vooruit","Terugspoelen",
      "Lijst","Raster","Zoekopdracht","Zoekbalk","Sorteren","Filteren","Zoekresultaten","More options",
      "Afbeeldingen","Video's","Video's bekijken","Meer tonen","Volgende video","Vorige video","Volgende pagina","Vorige pagina",
      "Volledig scherm afsluiten","Fullscreen","Exit fullscreen","Images","Videos","Next video","Previous video","Search results"));
    static boolean player(String name){
        return name!=null&&name.matches("(?iu)Afspelen|Pauzeren|Pauze|Hervatten|Volledig scherm(?: afsluiten)?|Play|Pause|Vooruit|Terugspoelen|Volgende video|Vorige video|Fullscreen|Exit fullscreen|Next video|Previous video");
    }
    static boolean blocked(String pkg,String label){
        return !Assistant.clean(pkg,200)||!Assistant.clean(label,96)||Goal.sensitive(pkg)||SENSITIVE_APP.matcher(pkg+" "+label).find();
    }
    static boolean privateText(CharSequence text){
        return text!=null&&PRIVATE.matcher(text.subSequence(0,Math.min(text.length(),MAX_GOAL))).find();
    }
    private static final Pattern BOOK_NOUN=Pattern.compile("(?iu)\\b(?:welk|dit|dat|een|het|mijn) boek\\b");
    static boolean restricted(String s){return restricted(s,null);}
    private static boolean restricted(String s,ScanText scan){
        return !Assistant.clean(s,MAX_GOAL)||(scan==null?privateText(s):scan.privateText(s))||
            RISK.matcher(BOOK_NOUN.matcher(s).replaceAll("lectuur")).find();
    }
    static boolean canShare(String s){return Assistant.clean(s,88)&&!restricted(s);}
    // Same privacy and risk classifiers; the traversal may already have
    // tested this exact normalized string. Never infer safety from a node,
    // prefix, hash, event, or a label that merely looks similar.
    static boolean canShare(String s,ScanText scan){
        return Assistant.clean(s,88)&&!restricted(s,scan);
    }
    // ASCII is the common path on Android toolbars and WebViews. Keep the
    // original Unicode equalsIgnoreCase fallback (e.g. dotted I).
    private static final Map<String,String> NAV_ASCII=new HashMap<>();
    static {for(String name:NAV)NAV_ASCII.put(name.toLowerCase(Locale.ROOT),name);}
    static String standard(String s){
        if(s==null)return null;
        if(s.indexOf(0x2019)>=0)s=s.replace((char)0x2019,(char)39);
        String v=Assistant.label(s);
        if(v!=null)return NAV.contains(v)?v:null;
        if(s.length()>32)return null;
        boolean ascii=true;
        for(int i=0;i<s.length();i++)if(s.charAt(i)>127){ascii=false;break;}
        if(ascii)return NAV_ASCII.get(s.toLowerCase(Locale.ROOT));
        for(String name:NAV)if(name.equalsIgnoreCase(s))return name;
        return null;
    }
    static boolean draft(String value){
        return value!=null&&value.startsWith("taak live ")&&GoalInput.allowed(value.substring(10));
    }
    /** One explicitly selected exchange. Never carries images, permissions,
     * an earlier option index, account data or another nested exchange. */
    static final class Prior {
        final String goal,answer;
        private Prior(String g,String a){goal=g;answer=a;}
        static Prior from(String goal,String answer){
            if(restricted(goal))return null;
            boolean include=Assistant.clean(answer,240)&&!restricted(answer);
            return new Prior(goal,include?answer:"");
        }
    }
    static boolean guideOnly(String goal){
        String s=goal.trim().toLowerCase(Locale.ROOT).replaceFirst("^(?:live|help live)[, ]+","");
        return s.matches("^(?:kijk mee|alleen kijken|alleen meekijken|leg uit|leg me uit|leg mij uit|wijs|waar zit|waar kan ik|waar vind ik|hoe kan ik|wat zie je|help mij begrijpen|help me begrijpen)(?:\\b.*)?$")||
               s.matches(".*\\b(?:niet klikken|niet tikken|niets aantikken|niks aantikken|niks doen|niets doen|niet bedienen|zonder te tikken|zonder te klikken|niet aanraken)\\b.*");
    }
    // Optional form of address in an already opened composer. Never parse
    // this in a dictated answer, a document, or text coming from an app.
    static String addressed(String text){
        return text.replaceFirst("(?iu)^jarvis(?:[,!:] *| +)(?=\\S)","");
    }
    private static final java.util.regex.Pattern MENU_START=java.util.regex.Pattern.compile(
        "(?iu)^(?:(?:open|kies)(?: eerst)? |(?:tik|klik|druk)(?: eerst)? op |(?:ga|navigeer)(?: eerst)? naar )"+
        "(?:(?:de|het) )?(?:(?:knop|tabblad|menuoptie) )?([^,.;!?]{1,32}?)(?:[.,] *| +en +)(?:en +)?"+
        "(?:(?:dan|daarna|vervolgens) +)?(?:open|ga|tik|klik|druk|kies|navigeer|stop|bekijk|lees|beschrijf|vergelijk|onderzoek|controleer|geef|vertel|vat|bepaal|toon|laat zien|zoek naar)\\b");
    static boolean menuSequence(String goal){
        if(goal==null||goal.length()>12000||goal.indexOf('\n')>=0)return false;
        java.util.regex.Matcher m=MENU_START.matcher(goal);
        if(!m.find())return false;
        String label=standard(m.group(1));
        return label!=null&&label.equalsIgnoreCase(m.group(1))&&canShare(label)&&!player(label)&&
            !label.matches("Instellingen|Settings|Thema|Taal|Proefknop|Volgende video|Vorige video");
    }
    static boolean multiStep(String goal){
        return goal.matches("(?iu).*\\b(?:daarna|vervolgens|vergelijk|controleer of|zoek uit|en dan|en (?:ga|kijk|typ|schrijf|laat|open|zoek|geef|zet|toon|vertel|wissel|selecteer|kies|tik|veeg|controleer|keer|vat))\\b.*");
    }
    // A literal list marker belongs to the foreground window, even if its
    // name also happens to be the label of another installed application.
    static final class ScrollGoal {
        private static final Pattern FORM=Pattern.compile("(?iu)^(?:scrol{1,2}|blader) (omlaag|omhoog)"+
            "(?: tot(?:dat)?|(?: en|,)? stop (?:als|zodra|wanneer)) (?:je )?(?:de |het )?"+
            "(knop|menuoptie|tabblad|kop|titel) [‘\"'“«]?([\\p{L}][\\p{L}\\p{M}\\p{N} -]{1,54}[\\p{L}\\p{M}\\p{N}])[’\"'”»]?"+
            " (?:ziet|zichtbaar is|in beeld is)[.! ]*$");
        private static final Pattern EXCLUDE=Pattern.compile("(?iu)\\b(?:geen|niet|nooit|zonder|behalve|misschien|tenzij|eventueel|anders|ofwel|negeer|en|of|dan|na|daarna|als|zodra|tot|tik|open|kies|scroll|druk|stop|maar)\\b|\\d{7,}");
        // Short form still grants only scroll, never a click or an app
        // switch. Multi-step requests continue to go through the full task.
        private static final Pattern SEEK=Pattern.compile("(?iu)^(?:(?:scrol{1,2}|blader) (?:naar|tot) |(?:zoek|vind) (?:op|in) (?:deze|dit|de|het) (?:pagina|lijst|scherm|artikel) (?:naar )?)"+
                "(?:(?:de |het )?(knop|menuoptie|tabblad|kop|titel|tekst|resultaat) )?"+
                "(?:‘([^‘’]+)’|“([^“”]+)”|\"([^\"]+)\"|'([^']+)'|«([^«»]+)»|([\\p{L}][\\p{L}\\p{M}\\p{N} -]{1,54}[\\p{L}\\p{M}\\p{N}]))[.! ]*$");
        private static final Pattern SIMPLE=Pattern.compile("(?iu)[\\p{L}][\\p{L}\\p{M}\\p{N} -]{1,54}[\\p{L}\\p{M}\\p{N}]");
        private static final Pattern NONAME=Pattern.compile("(?iu)\\b(?:boven|beneden|bovenaan|onderaan|bovenkant|onderkant|omhoog|omlaag|einde|begin|links|rechts|eventjes|sneller|verder|bovenste|onderste|zichtbaar|ziet|totdat|vindt|doorgaan|daar|iets|alles|eerst|geef|vertel|bekijk|toon|lees|kies|toch|hier|heen|hetzelfde|volgende|vorige|pagina|vanaf|elke|waar|naar|tweede|dit|dat|plaats|wordt|ditmaal|detail|hierboven|hieronder|knop|tekst|scherm|terug)\\b");
        final String direction,label;
        final boolean button,shortForm;
        boolean startedInside;
        private volatile boolean backtrack;
        void turnUp(){if(shortForm)backtrack=true;}
        boolean upward(){return backtrack||direction.equals("Omhoog");}
        String heading(){return upward()?"Omhoog":"Omlaag";}
        private ScrollGoal(String name,String role){
            direction="Omlaag";label=name;shortForm=true;
            button=role!=null&&role.matches("(?iu)knop|menuoptie|tabblad");
        }
        private ScrollGoal(Matcher m){
            shortForm=false;
            direction=m.group(1).equalsIgnoreCase("omlaag")?"Omlaag":"Omhoog";
            label=m.group(3);
            button=m.group(2).matches("(?iu)knop|menuoptie|tabblad");
        }
        static ScrollGoal parse(String text){
            if(text==null||text.length()>140)return null;
            Matcher m=FORM.matcher(text);
            if(m.matches())return !EXCLUDE.matcher(m.group(3)).find()&&!restricted(text)?new ScrollGoal(m):null;
            m=SEEK.matcher(text);
            if(!m.matches()||restricted(text))return null;
            for(int i=2;i<=7;i++){
                String name=m.group(i);
                if(name==null)continue;
                if(!SIMPLE.matcher(name).matches()||EXCLUDE.matcher(name).find()||!canShare(name)||
                    i==7&&(NONAME.matcher(name).find()||name.matches("(?iu).+ [0-9]+ (?:keer|pagina.s)")))return null;
                return new ScrollGoal(name,m.group(1));
            }
            return null;
        }
        boolean allows(Choice option){
            return "scroll".equals(option.type)&&heading().equals(option.label);
        }
        boolean visible(List<Choice> options,Collection<String> seen){
            for(Choice item:options)if(("nav".equals(item.type)||"named".equals(item.type))&&
                    label.equalsIgnoreCase(item.label))return true;
            if(!button)for(String item:seen)if(label.equalsIgnoreCase(item))return true;
            return false;
        }
    }
    static boolean currentResult(String goal){
        return goal!=null&&goal.length()<135&&goal.matches("(?iu)^(?:open|ga naar) (?:(?:de |het )?(?:artikel|resultaat|titel|item|detailpagina van) )"+
            "[‘“«\"'][\\p{L}][\\p{L}\\p{M}\\p{N} -]{1,54}[\\p{L}\\p{M}\\p{N}][’”»\"'][.!]?$");
    }
    // A request to read the whole current page can grant scrolling,
    // never an interaction with an item or a switch to another app.
    private static final Pattern READ_PAGE=Pattern.compile("(?iu)^(?:(?:kun|kan|wil) (?:je|jij) (?:even )?)?(?:(?:geef (?:me )?(?:een )?(?:korte )?samenvatting van|wat staat er op) (?:deze |dit |de |het )?(?:hele |gehele |volledige )?(?:pagina|webpagina|artikel|lijst|tabel)|vat (?:deze |dit |de |het )?(?:hele |gehele |volledige )?(?:pagina|webpagina|artikel|lijst|tabel) (?:helemaal |volledig )?samen|(?:lees|bekijk|analyseer|vergelijk|doorzoek) (?:deze |dit |de |het )?(?:(?:hele |gehele |volledige )(?:pagina|webpagina|artikel|lijst|tabel)|(?:pagina|webpagina|artikel|lijst|tabel) (?:helemaal|volledig|van boven tot onder))|vergelijk alle [\\p{L}][\\p{L}\\p{M}\\p{N}_ -]{1,35} op deze (?:pagina|webpagina|lijst))(?=$|[ .,!?:])");
    private static final Pattern OTHER_ACTION=Pattern.compile("(?iu)\\b(?:niet|geen|nooit|zonder|tenzij|klik|tik|veeg|open|druk|stuur|verstuur|koop|bestel|plak|kopieer|schrijf|noteer|notitie|bewaar|download|verwijder|sluit|installeer|verzend|log in|wijzig|vul in|ga naar|meld aan|bel|plaats|speel|deel met|email|druk op|start|ga terug|zet aan|sla op)\\b");
    private static final Pattern SUMMARY=Pattern.compile("(?iu)^(?:(?:kun|kan|wil|zou) (?:je|jij) (?:voor (?:me|mij) )?)?(?:(?:even|kort|graag) )?(?:(?:deze|dit|de|het) )?(?:(?:hele|gehele|volledige) )?(?:pagina|webpagina|artikel|lijst|tabel) (?:(?:even|kort|volledig|helemaal|voor me|voor mij) )?(?:samenvatten|samengevat)(?=$|[ .,!?:])");
    private static final Pattern AT_HAND=Pattern.compile("(?iu)\\b(?:deze (?:pagina|website|site|lijst|tabel|keuzes|resultaten|producten|opties|aanbiedingen|artikelen)|dit (?:artikel|overzicht|scherm|menu)|op (?:dit|mijn|het) scherm|huidige (?:pagina|lijst|scherm)|in beeld)\\b");
    // Do not turn a bounded or conditional request into an unrestricted
    // page walk. Leave it to the ordinary step-by-step agent.
    private static final Pattern READING_LIMIT=Pattern.compile("(?iu)\\b(?:stop(?:pen|t)?|wacht(?:en)?|zodra|totdat|tenzij|voordat|behalve|pauze(?:er|ren)?|sla .{0,30}over|ga terug|wissel|alleen (?:wat|het deel|het scherm|dit scherm|de zichtbare)|(?:scrol{1,2}|swipe)\\w*|(?:hoogstens|maximaal|precies|na) (?:\\d+|één|een|twee|drie|vier|vijf|zes|zeven|acht|negen|tien) (?:keer|scherm(?:en|deel|delen)?|beweging(?:en)?|pagina(?:[’\\x27]s)?|stap(?:pen)?))\\b");
    static boolean pageQuestion(String goal){
        return goal!=null&&goal.length()<=1200&&AT_HAND.matcher(goal).find()&&!READING_LIMIT.matcher(goal).find()&&!OTHER_ACTION.matcher(goal).find()&&
            goal.matches("(?iu)^(?:wat|wie|welke|hoeveel|waarom|hoe (?:duur|laat|vaak|lang|hoog|groot|ver)|waar staat|vergelijk|controleer|vind uit|bepaal)\\b.+")&&
            !guideOnly(goal)&&!goal.matches("(?iu).*\\b(?:alleen|enkel|zichtbare|zonder|overslaan|verplaats|hierna|daarna|kan ik|moet ik)\\b.*");
    }
    private static final Pattern SCOPE_LIST=Pattern.compile("(?iu)\\b(?:deze (?:lijst|tabel|keuzes|resultaten|producten|opties|aanbiedingen|artikelen)|dit overzicht|huidige lijst)\\b");
    private static final Pattern SET_REQUEST=Pattern.compile("(?iu)^(?:hoeveel|vergelijk)\\b|\\b(?:alle|alles|totaal|totaalprijs|gemiddelde?|mediaan|verschil|meeste?|minste?|som)\\b|\\b(?:de|het) (?!lijst\\b)[a-zà-öø-ÿ]{2,}st(?:e)?\\b");
    private static final Pattern NEAR_ONLY=Pattern.compile("(?iu)\\b(?:zichtba{1,2}r\\w*|zicht|alleen|enkel|huidig\\w* scherm|scherm\\w*|in beeld|nu|hier|hierboven|hieronder|deel|eerste|laatste|bovenste|onderste|tweede|derde|voorste|begin|eind|vanaf|tot|eerder|verder|bovenaan|onderaan|boven|onder|omhoog|omlaag|terug|beneden|verplaats|geselecteerd\\w*|gemarkeerd\\w*|overslaan|hierna|daarna|als|overige|maximaal|hoogstens|hooguit|beperk\\w*|slechts|mijn keuze|kan ik|moet ik|per pagina|vorige|volgende)\\b");
    // An aggregate needs the whole set. This only specializes an already
    // approved single-app reading task, before its first observation.
    static boolean collection(String goal){
        return pageQuestion(goal)&&!NEAR_ONLY.matcher(goal).find()&&
               SCOPE_LIST.matcher(goal).find()&&SET_REQUEST.matcher(goal).find();
    }
    static boolean readHere(String goal){return fullPage(goal)||pageQuestion(goal);}
    static boolean fullPage(String goal){
        return goal!=null&&goal.length()<=1200&&!READING_LIMIT.matcher(goal).find()&&(READ_PAGE.matcher(goal.trim()).find()||SUMMARY.matcher(goal.trim()).find())&&!OTHER_ACTION.matcher(goal).find();
    }
    static boolean thisPage(String goal){return ScrollGoal.parse(goal)!=null||currentResult(goal)||readHere(goal);}
    static boolean maySearch(String goal,String query){
        return Assistant.clean(query,100)&&query.equals(query.trim())&&(!restricted(query)||GoalInput.lookup(goal,query))&&
            !query.matches(".*[;|<>\\x60\\\\/$:=].*")&&Goal.mentions(goal,query)&&!Phone.key(query).isEmpty();
    }
    // A proposed name never becomes an Intent or a partial app search.
    static Phone.Entry recommend(String label,List<Phone.Entry> items){
        String key=Phone.key(label),known=Aliases.packages.get(key);
        if(key.isEmpty())return null;
        Phone.Entry found=null;
        for(Phone.Entry item:items){
            if(known!=null?!known.equals(item.pkg):!key.equals(item.labelKey))continue;
            if(found!=null||blocked(item.pkg,item.label))return null;
            found=item;
        }
        return found;
    }
    /** Prefer the longest phrase, in spoken order. In particular
     * "YouTube Music" must not also select "YouTube". */
    static List<Phone.Entry> suggest(String message,List<Phone.Entry> items){
        if(thisPage(message))return Collections.emptyList();
        Map<String,Phone.Entry> byPkg=new HashMap<>(),lookup=new HashMap<>();
        Set<String> duplicate=new HashSet<>();
        for(Phone.Entry e:items){
            byPkg.put(e.pkg,e);
            if(e.labelKey.length()>=4&&lookup.put(e.labelKey,e)!=null)duplicate.add(e.labelKey);
        }
        for(String key:duplicate)lookup.remove(key);
        for(Map.Entry<String,String> a:Aliases.packages.entrySet()){
            Phone.Entry app=byPkg.get(a.getValue());
            if(app==null)lookup.remove(a.getKey());else lookup.put(a.getKey(),app);
        }
        ArrayList<Phone.Entry> chosen=new ArrayList<>();
        String[] parts=message.split("[^\\p{L}\\p{M}\\p{N}]+");
        for(int i=0;i<parts.length&&chosen.size()<3;){
            String key="";int next=i+1;Phone.Entry best=null;
            for(int j=i;j<Math.min(i+5,parts.length);j++){
                key+=Phone.key(parts[j]);Phone.Entry e=lookup.get(key);
                if(e!=null){best=e;next=j+1;}
            }
            if(best!=null&&!chosen.contains(best))chosen.add(best);
            i=next;
        }
        return chosen;
    }
    static String id(){return UUID.randomUUID().toString().replace("-","");}
    static boolean different(int[] previous,int[] current){
        if(previous==null||current==null)return previous!=current;
        if(previous.length!=current.length)return true;
        int changed=0;
        for(int i=0;i<current.length;i++){
            int a=previous[i],b=current[i];
            int delta=Math.abs(((a>>16)&255)-((b>>16)&255))+Math.abs(((a>>8)&255)-((b>>8)&255))+Math.abs((a&255)-(b&255));
            if(delta>92&&++changed>current.length/18)return true;
        }
        return false;
    }
    static final class Choice {
        final String type,label,identity;
        Choice(String type,String label,String identity){
            if(!Assistant.clean(label,96)||identity==null)throw new IllegalArgumentException("Keuze");
            this.type=type;this.label=label;this.identity=identity;
        }
        boolean same(Choice that){
            return that!=null&&type.equals(that.type)&&label.equals(that.label)&&identity.equals(that.identity);
        }
        boolean allowed(boolean watch,boolean vision){
            if(watch&&!"mark".equals(type)&&!"named".equals(type))return false;
            switch(type){
                case "mark":return (vision&&canShare(label))||standard(label)!=null;
                case "nav":return standard(label)!=null&&!restricted(label);
                case "review":return vision&&canShare(label);
                case "named":return canShare(label);
                case "write":return "Leeg tekstveld".equals(label);
                case "compose":return TextCommand.compose(label)!=null;
                case "app":case "back":case "search":case "input":case "scroll":return !restricted(label);
                default:return false;
            }
        }
        boolean manual(){return "write".equals(type)||"compose".equals(type)||"review".equals(type)||"named".equals(type)||"back".equals(type);}
    }
    static final class Decision {
        int reached,total,pages;
        boolean browse,verified;
        int markerIndex;
        String reason="";
        final String action,value,text;
        final int index,x,y;
        final boolean local;
        Decision(String action,int index,int x,int y,String value,String text){
            this(action,index,x,y,value,text,false);
        }
        Decision(String action,int index,int x,int y,String value,String text,boolean local){
            this.local=local;
            this.action=action;this.index=index;this.x=x;this.y=y;this.value=value;this.text=text;
        }
        static int messageLimit(String action){return "done".equals(action)?3000:650;}
        boolean allowed(String goal,List<Choice> options,boolean watch,boolean vision){
            return allowed(goal,options,watch,vision,false);
        }
        boolean allowed(String goal,List<Choice> options,boolean watch,boolean vision,boolean plannedSearch){
            if(action==null||!Assistant.clean(text,messageLimit(action))||value==null)return false;
            if(action.equals("choose")){
                if(index<1||index>options.size()||x!=0||y!=0)return false;
                Choice item=options.get(index-1);
                if(!item.allowed(watch,vision))return false;
                if(verified&&(!local||watch||browse||!"nav".equals(item.type)||!value.isEmpty()||
                        markerIndex<1||markerIndex>options.size()||markerIndex==index||
                        !"nav".equals(options.get(markerIndex-1).type)))return false;
                if("named".equals(item.type)&&!new LiveTargets(goal).includes(item.label))return false;
                if("write".equals(item.type))return !watch&&TextCommand.proposal(goal,value);
                if("compose".equals(item.type))return !watch&&TextCommand.wantsDraft(goal)&&value.isEmpty();
                if(plannedSearch&&vision&&!watch&&!local&&"search".equals(item.type)&&BrowserSearch.safe(value))return true;
                return ("input".equals(item.type)||"search".equals(item.type))?maySearch(goal,value):value.isEmpty();
            }
            if(verified||index!=0||!value.isEmpty())return false;
            if(action.equals("inspect"))return !watch&&!vision&&x==0&&y==0;
            if(action.equals("point"))return vision&&x>=0&&x<=1000&&y>=0&&y<=1000;
            return x==0&&y==0&&(action.equals("done")||action.equals("ask")||action.equals("wait")||(watch&&action.equals("watch")));
        }
    }
    static String duration(int ms){
        if(ms<1000)return ms+" ms";
        return String.format(Locale.ROOT,"%.2f",ms/1000f).replace('.',',')+" s";
    }
    static int wakeDelay(int attempt){
        return attempt<=3?55:attempt<=6?110:attempt<=11?180:300;
    }
    static int settleDelay(long age,int attempts){
        if(age>=64||attempts>=5)return 0;
        return (int)Math.max(18,65-age);
    }
    // Independent local evidence; no page content, model output or
    // pending accessibility events are retained in the counters.
    enum PageVerdict { INCOMPLETE, CHECK_EDGE, COMPLETE }
    static final class Coverage {
        private int parts;
        private boolean pendingDown,invalid,edge;
        void clear(){parts=0;pendingDown=invalid=edge=false;}
        void moved(String where){
            edge=false;
            if("Omlaag".equals(where)){
                if(parts<1||pendingDown)invalid=true;
                pendingDown=true;
            }else if(!"Omhoog".equals(where)||parts>0)invalid=true;
        }
        void view(boolean up,boolean down,boolean moved,boolean checked){
            edge=false;
            if(!up&&down&&parts==0)parts=1;
            if(up&&pendingDown&&moved){
                parts++;pendingDown=false;
            }
            edge=up&&!down&&checked;
        }
        PageVerdict verdict(int claimed){
            if(invalid||pendingDown||parts<2||parts>48||parts!=claimed)return PageVerdict.INCOMPLETE;
            return edge?PageVerdict.COMPLETE:PageVerdict.CHECK_EDGE;
        }
    }
    static final class Run {
        final Coverage coverage=new Coverage();
        final String goal;final boolean watch;
        boolean vision;
        final LiveTargets targets;
        final ScrollGoal scroll;
        final boolean reading;
        boolean readPage;
        long end;
        final boolean task;
        final int maxTurns,maxActions;
        String id=id();
        private int epoch=1,turns,actions,waits,unstable,rejected,consecutiveFailures;
        int tick;
        private boolean stopped,paused,pending;
        private String previous="",lastTarget="";
        private int repeats;
        private final ArrayDeque<String> history=new ArrayDeque<>(32);
        private long sent;
        Run(String goal,boolean watch,boolean vision,long now){
            this(goal,watch,vision,now,false);
        }
        Run(String goal,boolean watch,boolean vision,long now,boolean assisted){
            if(!GoalInput.allowed(goal))throw new IllegalArgumentException("Ongeldige opdracht");
            task=assisted&&!watch;
            readPage=task&&fullPage(goal);
            reading=readPage||task&&pageQuestion(goal);
            maxTurns=task?TASK_TURNS:MAX_TURNS;maxActions=task?TASK_ACTIONS:MAX_ACTIONS;
            this.goal=goal;targets=new LiveTargets(goal);scroll=watch?null:ScrollGoal.parse(goal);
            this.watch=watch;this.vision=vision;end=now+LIMIT_MS;
        }
        int tag(){return epoch;}
        int count(){return actions-rejected;}
        void progressed(long now){
            if(task&&valid(epoch,now)&&!pending){end=now+LIMIT_MS;consecutiveFailures=0;}
        }
        boolean failedNavigation(){
            if(stopped||paused||watch||actions<=rejected)return false;
            rejected++;consecutiveFailures++;
            return (task?consecutiveFailures<6:rejected<2)&&count()<maxActions&&turns<maxTurns;
        }
        int turns(){return turns;}
        boolean waiting(){return pending&&!paused&&!stopped;}
        boolean paused(){return paused&&!stopped;}
        boolean valid(int tag,long now){return tag==epoch&&!paused&&!stopped&&now<end;}
        void selectReader(boolean singleList){
            if(turns==0&&task&&reading&&vision&&!readPage&&singleList&&collection(goal))readPage=true;
        }
        boolean begin(int tag,long now){
            if(!valid(tag,now)||pending||turns>=maxTurns)return false;
            pending=true;turns++;tick++;sent=now;return true;
        }
        boolean receive(int tag,String run,int number,long now){
            if(!valid(tag,now)||!pending||!id.equals(run)||number!=tick)return false;
            pending=false;return now-sent<=ANSWER_AGE;
        }
        boolean reserve(int tag,long now,String scene,Choice choice){
            return reserve(tag,now,scene,choice,false);
        }
        boolean reserve(int tag,long now,String scene,Choice choice,boolean advanced){
            if(!valid(tag,now)||pending||watch||count()>=maxActions||!choice.allowed(watch,vision)||"mark".equals(choice.type))return false;
            if(scroll!=null&&!scroll.allows(choice))return false;
            if(reading&&(!vision||!"scroll".equals(choice.type)||
                    !("Omhoog".equals(choice.label)||"Omlaag".equals(choice.label))))return false;
            if("named".equals(choice.type)&&!targets.includes(choice.label))return false;
            String key=scene+"\n"+choice.type+"\n"+choice.identity;
            if(previous.equals(key)||Collections.frequency(history,key)>=2)return false;
            // An animation, clock or video can change the pixels while an
            // ineffective action is repeated. Also cap the logical target.
            String target=choice.type+"\n"+choice.label;
            repeats=lastTarget.equals(target)?repeats+1:1;
            boolean scroll="scroll".equals(choice.type);
            if(repeats>(scroll?4:2)&&!(task&&scroll&&advanced))return false;
            if(history.size()==32)history.removeFirst();
            lastTarget=target;previous=key;history.addLast(key);actions++;waits=unstable=0;return true;
        }
        boolean waitMore(){return ++waits<=(task?6:2);}
        int waits(){return waits;}
        boolean changedTooOften(){return ++unstable>2;}
        void pause(){epoch++;paused=true;pending=false;}
        boolean resume(long now){
            if(!paused()||now>=end||turns>=maxTurns)return false;
            epoch++;id=id();tick=0;coverage.clear();paused=false;unstable=waits=0;return true;
        }
        // Only a protected-window pause with an idle, matching link can
        // continue the same task. Ordinary pauses use a new run as before.
        boolean resumeObservation(long now){
            if(!task||!vision||watch||reading||scroll!=null||tick<=0||pending||
               !paused()||now>=end||turns>=maxTurns||count()>=maxActions)return false;
            epoch++;paused=false;unstable=waits=0;return true;
        }
        void stop(){epoch++;pending=false;stopped=true;history.clear();coverage.clear();previous="";}
    }
}
