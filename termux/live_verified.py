"""Ephemeral model-selected structural navigation; never terminal or writing."""
from dataclasses import dataclass
import live_ahead
from live_route import conditions
from live_progress import receipt, confirmed, signature

FIELD = 'vooruit'
# A conservative subset of the existing navigation vocabulary. Preferences,
# result rows and filters are not speculative targets.
PAGES = tuple(x for x in live_ahead.PAGES if x not in ('Filters','Weergave','Details','Kaart','Tabbladen'))
# Map views are ordinary structural destinations in a pure menu, not controls
# for a selected search result.
PAGES = (*PAGES, 'Kaart')
CHROME = ('Home','Zoeken','Zoek','Search','Eén scherm terug')
SCHEMA = dict(type='array',items=dict(type='object',additionalProperties=False,
    properties={k:dict(type='string',enum=list(PAGES)) for k in ('label','marker')},
    required=['label','marker']))
INSTRUCTION = (
    'Optioneel vooruit: maximaal twee GEORDENDE gewone navigatiestappen na je huidige choose. '
    'Geef per stap label en een andere verwachte, unieke navigatieknop marker op dat volgende scherm. '
    'Voorspel uitsluitend noodzakelijke tussenmenu’s op dezelfde app, niet de eindpagina. '
    'Kies [] bij twijfel, lezen van inhoud, laden, scrollen, zoeken, toestemming of resultaat. '
    'Gebruik vooruit OF na_openen, nooit beide. De telefoon controleert iedere stap opnieuw. '
    'Een voorspelling is geen bewijs en geen uitgevoerde stap.'
)

@dataclass(frozen=True)
class Step:
    label: str
    marker: str

def parse(raw):
    """Reject the entire optional proposal, including its otherwise valid prefix."""
    if not isinstance(raw,list) or not 1<=len(raw)<=2:return ()
    steps=[]
    for item in raw:
        if not isinstance(item,dict) or set(item)!={'label','marker'}:return ()
        label,marker=item['label'],item['marker']
        if label not in PAGES or marker not in PAGES or label==marker:return ()
        steps.append(Step(label,marker))
    if len({s.label for s in steps})!=len(steps):return ()
    return tuple(steps)
