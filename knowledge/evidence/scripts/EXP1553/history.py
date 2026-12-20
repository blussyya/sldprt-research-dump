"""Check that stamped rosters include earlier bodies without selecting a live head."""
from collections import Counter
import json
from pathlib import Path
import sys

g=json.load(Path(sys.argv[1]).open())
n=json.load(Path(sys.argv[2]).open())
roster={(r[0],r[3]):[x[0]for x in r[9]]for r in g['rows']if len(r)>9}
p=g['proposed']
c=Counter()
for h,i,a,z,k in p:c[k]+=z-a
assert len(p)==464 and sum(c.values())==1624
assert sum(v for k,v in c.items()if 'Unknown'in k)==320
for r in n:
    keys=roster[r['h'],r['a']]
    for side in ('own','sibling'):
        x=r[side];assert x['atoms']==[105]
        assert sorted(set(x['atoms']+x['earlierAtoms']))==keys==[101,102,103,104,105]
        assert not x['forkAtoms']
    assert not r['sameOwn'] and not r['sameSibling']
print(json.dumps(dict(checkedArchives=len(roster),exactOwnUnion=len(n),exactSiblingUnion=len(n),
    liveOnlyMatches=0,counts=g['counts'],atlasBytesByLabel=c),sort_keys=True,separators=(',',':')))
