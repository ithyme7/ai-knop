"""Only alternate the syntactic entry, never destination, app or fixture."""
import re
PATTERN=re.compile(r"(?:Open|Vind en open) (‘(?:Bibliotheek|Collectie|Onderwerpen|Details|Dossier) [1-9][0-9]{2}-[0-9]{1,3}’ in Routeproef Atlas\.)")
def find_form(goal):
    m=PATTERN.fullmatch(goal) if isinstance(goal,str) else None
    if not m:raise ValueError('not the known exact named corpus goal')
    return 'Vind en open '+m[1]
