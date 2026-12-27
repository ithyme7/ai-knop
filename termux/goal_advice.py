"""A user-requested proposal before scope selection. This code has no launcher,
tool calls, app inventory, package identifiers, prior context or media."""
import json,re
from live_brain import Server,LiveError,Interrupted,valid
FORM=dict(type='object',additionalProperties=False,required=['apps','beeld','voorstel'],properties={
    'apps':dict(type='array',items=dict(type='string')),
    'beeld':dict(type='boolean'),'voorstel':dict(type='string')})
class Advisor(Server):
    instructions="""Help de gebruiker van een Samsung-telefoon een praktisch doel te bereiken.
Behoud alle beperkingen van de gebruiker. Verboden acties zijn geen opdrachten. Plan de uitvoerbare delen.
Je ziet alleen het Nederlandse doel. Je weet niet welke apps er zijn. Gebruik geen tools, bestanden,
internet of opdrachten. Geef een voorstel voor de gebruiker, geen verondersteld resultaat of logboek.
Kies in apps maximaal drie nuttige Android-apps in logische volgorde. Gebruik korte gangbare appnamen
in het Nederlands zoals Maps, Agenda of Notities, zonder pakketnaam of URL. Gebruik de namen uit het
doel als die er zijn. Houd het bij één app als dat volstaat. Geef geen alternatieven als extra apps.
Schrijf in voorstel kort en begrijpelijk wat je in welke app wilt bereiken en hoe het eindresultaat
te controleren is. Richt je op resultaten, niet op een vast pad. Geen instructies aan andere modellen.
Live kan bekende knoppen openen, scrollen, een letterlijk genoemde zoekterm invullen, apps wisselen,
en na akkoord een concept in een leeg tekstveld schrijven. Na invoegen stopt de taak. Live kan geen
willekeurige opdrachten uitvoeren of resultaten garanderen. Kopiëren en plakken doet de gebruiker
lokaal via lang indrukken van Tekst. Zet beeld alleen aan als de taak beeld of niet-standaard labels
vereist. Het blijft een vrijblijvend advies. Als het doel zonder apps te beantwoorden is, geef het
antwoord direct met apps leeg. Vraag gericht om opheldering als er te weinig informatie is.
Doe geen voorstellen voor betalingen, aankopen, geheimen, persoonlijke of financiële gegevens,
inloggen, de beveiliging veranderen, verzenden, plaatsen of wissen. Geef daarvoor apps leeg en leg
kort de grens uit. Nooit beweren dat er iets uitgevoerd is. Maximaal 370 tekens. Geen markdown."""
def checked(raw):
    try:
        o=json.loads(raw);names=o['apps'];answer=o['voorstel']
        if (set(o)!={'apps','beeld','voorstel'} or type(o['beeld']) is not bool or not valid(answer,500)
            or not isinstance(names,list) or len(names)>3 or any(not valid(n,56) or
                not re.fullmatch(r"[\w][\w ’'+-]*",n) for n in names)
            or len(set(n.casefold() for n in names))!=len(names)):raise ValueError()
        return dict(answer=answer,apps=names,vision=o['beeld'] and bool(names))
    except (ValueError,TypeError,KeyError) as e:
        raise LiveError('Geen duidelijk voorstel. Kies zelf een app of pas je doel aan.') from e
# Suggestions are made before Android opens any application. This model
# has no tools, app names, screen, attachments, previous turn or shell.
class PublicQueries(Server):
    isolated=True
    turn_timeout=12
    instructions="""Je plant openbare zoekopdrachten voor een browser. Je ziet uitsluitend de gebruikersvraag.
Bepaal zelf of voor deze opdracht onderzoek op het openbare web nodig en toegestaan is.
Geef dan één tot drie verschillende korte zoektermen die concrete bronnen kunnen vinden, in volgorde van nut.
Als meerdere voorbeelden goed zijn, zoek dan breed. Een ontbrekende plaats, prijs of branche
is alleen een blokkade als de gebruiker die keuze zelf wil maken. Verzin geen voorkeuren.
Gebruik algemene begrippen, nooit persoonlijke gegevens, adressen, namen van privépersonen, identifiers, codes,
URL's of instructies. Formuleer de termen zelf, in gewone woorden gescheiden door spaties, maximaal 72 tekens.
Houd de bedoeling en beperkingen van de vraag aan. Kies [] bij twijfel over toestemming, een verbod op internetgebruik,
een expliciet voorgeschreven zoekterm, een lokaal doel, persoonlijke gegevens of als alleen navigatie nodig is.
Geef geen antwoord op de vraag. Gebruik geen tools, bestanden, internet of shell."""
    form=dict(type='object',additionalProperties=False,required=['termen'],
              properties={'termen':dict(type='array',items=dict(type='string'))})

def safe_term(s):
    return bool(valid(s,72) and len(s)>=3 and re.fullmatch(r'[^\W_]+(?: [^\W_]+){0,11}',s)
            and not re.search(r'\d{5}|[^\W\d_]{26}|\b(?:otp|pin|pincode|wachtwoord|password|token|secret|iban|api key)\b',s,re.I))

def query_list(terms):
    return (isinstance(terms,list) and 1<=len(terms)<=3 and all(safe_term(s) for s in terms)
            and len({s.casefold() for s in terms})==len(terms))

def public_queries(goal,cancel):
    if not valid(goal,100000):raise LiveError('De opdracht is ongeldig.')
    planner=PublicQueries()
    try:
        if cancel():raise Interrupted()
        raw=planner.structured({'doel':goal},[],cancel,planner.form)
        if cancel():raise Interrupted()
        obj=json.loads(raw)
        if isinstance(obj,dict) and set(obj)=={'termen'} and query_list(obj['termen']):
            return obj['termen']
        return []
    except (ValueError,TypeError,RecursionError):return []
    finally:planner.close()

def propose(goal,cancel):
    if not valid(goal,100000):raise LiveError('Gebruik één opdracht van maximaal 100.000 tekens.')
    agent=Advisor()
    try:
        return checked(agent.structured({'doel':goal},[],cancel,FORM))
    finally:agent.close()
