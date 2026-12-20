"""Propose only the checked count and ordered earlier atom IDs."""
from pathlib import Path
import json
import sys

proof=Path(sys.argv[1]);scope=Path(sys.argv[2])
allowed={(h,i,c,a,z) for x in json.loads(scope.read_text()) for h,i,c,a,z in x['rows']}
R={}
for x in json.loads(proof.read_text()):
    q=x['q']
    if sum(v['anchor'][-1]==q['owner'] for v in x.get('hits',[]))!=1:
        continue
    assert not q['shifted']
    h,i,c,a,z,p=(q[k] for k in ('file','index','code','start','end','at'))
    end=p+4+4*len(q['values'])
    assert (h,i,c,a,z) in allowed and a<=p<end<=z
    R.setdefault((h,i,c),[]).extend(((p,p+4,'archivedBodyAtoms.count'),(p+4,end,'archivedBodyAtoms.earlierIdsInReplayOrder')))
print(json.dumps([[*row,values] for row,values in sorted(R.items())],separators=(',',':')))
