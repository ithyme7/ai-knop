"""Paginated capability checks retain model preference and bound bad cursors."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'.local/share/ai'))
from live_brain import Server,ModelCatalog,RpcRejected
class Pages(Server):
    def __init__(self,*responses):
        super().__init__();self.responses=iter(responses);self.requests=[];self.catalog=ModelCatalog()
    def rpc(self,method,params):
        assert method=='model/list';self.requests.append(params)
        row=next(self.responses)
        if isinstance(row,Exception):raise row
        return row
def page(cursor=None,found=False):
    return {'data':[{'id':Server.preferred,'inputModalities':['image' if found else 'text']}],'nextCursor':cursor}
p=Pages(page('a'),page('b'),page(found=True))
assert p.discover_model()=={'model':p.preferred}
assert p.requests==[{'limit':80},{'limit':80,'cursor':'a'},{'limit':80,'cursor':'b'}]
assert p.catalog.get(p.preferred)
for responses,count in [([page('a'),page('a')],2),([page(1)],1),([page('a'*4097)],1),
                        ([page(str(i)) for i in range(4)],4),([page('a'),RpcRejected('no')],2)]:
    p=Pages(*responses);assert p.discover_model()=={} and len(p.requests)==count and not p.catalog.get(p.preferred)
p=Pages();p.preferred=None;assert p.discover_model()=={} and not p.requests
print('OK | exact image model discovered across pages; bounded repeated or malformed cursor; no negative cache')
