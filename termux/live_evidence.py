"""Conservative, task-local evidence scopes; never a source of permissions."""
import re
from live_route import norm

def search_apps(goal,apps):
    return list(search_terms(goal,apps))

def search_terms(goal,apps):
    # Only explicit imperative app-scoped searches, not app names mentioned
    # incidentally as query text or alternatives. The unreduced goal is
    # always sent to the model.
    found={}
    text=norm(goal)
    for app in apps:
        pattern=r"(?:^|[.!?;,]\s*|\b(?:en|daarna|vervolgens|and|then)\s+)(?:(?:kun|kan|wil) je |please |can you |could you )?(?:zoek|search) (?:in (?:de app |the app )?)"+re.escape(norm(app))+r" (?:naar|for)\s+"
        matches=list(re.finditer(pattern,text))
        if len(matches)==1:
            tail=text[matches[0].end():]
            found[app]=re.split(r'[.!?;]|\b(?:en|and|daarna|vervolgens|then)\s+(?=(?:zoek|search|open|eindig|finish|schrijf|compare|vergelijk)\b)',tail,maxsplit=1)[0].strip()
        elif matches:found[app]=''
    return found
