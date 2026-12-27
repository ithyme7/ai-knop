"""Only alternate the original exact corpus request verb. No graph/ID-based action."""
import re
PATTERN=re.compile(r"(?:Open|Vind en open) (‘(?:Bibliotheek|Collectie|Onderwerpen|Details) [1-9][0-9]{2}-[0-9]{1,3}’ in Routeproef Atlas[.])")
def planned(case,encounter):
    if case not in ('case-0000','case-0001','case-0002','case-0003') or encounter not in ('first','repeat'):raise ValueError('not planned wording trial')
    first_find=case in ('case-0001','case-0003')
    use_find=first_find if encounter=='first' else not first_find
    return 'find' if use_find else 'open'
def rephrase(goal,form):
    m=PATTERN.fullmatch(goal) if isinstance(goal,str) else None
    if not m or form not in ('find','open'):raise ValueError('not exact planned corpus phrase')
    return ('Vind en open ' if form=='find' else 'Open ')+m[1]
