"""Conservative, task-local evidence scopes; never a source of permissions."""
import re
from live_route import norm

def search_apps(goal,apps):
    # Only explicit imperative app-scoped searches, not app names mentioned
    # incidentally as query text or alternatives. The unreduced goal is
    # always sent to the model.
    found=[]
    text=norm(goal)
    for app in apps:
        pattern=r"(?:^|[.!?;,]\s*|\b(?:en|daarna|vervolgens|and|then)\s+)(?:(?:kun|kan|wil) je |please |can you |could you )?(?:zoek|search) (?:in (?:de app |the app )?)"+re.escape(norm(app))+r" (?:naar|for)\s+"
        if re.search(pattern,text):found.append(app)
    return found
