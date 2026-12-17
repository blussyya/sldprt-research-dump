"""Keep the exact support states, native vertex IDs and projection failures."""
from collections import Counter
import json
from pathlib import Path
import sys


def read(p):
    return json.loads(Path(p).read_text())


def main(poses,support,incidence):
    P=read(poses);S=read(support);I=read(incidence)
    lookup={(r[0],r[1],r[2],r[3]):r for r in P['rows']}
    counters=Counter()
    rows=[]
    for r in I['rows']:
        d,i,c,sketch,end,at,slot,position,pose,raw,key,scope,direct,proj,control,loops,offsets=r
        saved=lookup[d,i,c,at]
        assert not control
        candidates=[v for v in loops if v[-1]]
        if candidates:
            assert all(q[0]!='final' for q in candidates)
            counters['earlierLoopMatches']+=1
            counters[f'loops.{c}']+=1
            indices={q[4] for q in candidates}
            logical={q[5] for q in candidates}
            if len(indices)>1:
                counters['vertexIndexDiffersByState']+=1
                counters['vertexNodeIDDiffersByState']+=len(logical)>1
        else:
            assert any(x[3] for x in proj)
            counters['projectionOnlyInSupportState']+=1
            counters['directFinalOutsideSupportStates']+=any(x[0]=='final' for x in direct)
        rows.append([d,i,c,at,position,pose,saved[-2],scope,direct,candidates,offsets])
    return dict(placement=P['counts'],support=S['stats'],native=I['counts'],
                witnesses=counters,rows=rows)


if __name__=='__main__':
    print(json.dumps(main(*sys.argv[1:]),sort_keys=True,indent=2))
