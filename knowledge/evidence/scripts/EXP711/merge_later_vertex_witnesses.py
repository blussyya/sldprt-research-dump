"""Save the later receiver offsets and exact native loop identities."""
from collections import Counter
import json
from pathlib import Path
import sys


def read(path):
    return json.loads(Path(path).read_text())


def main(replay,receivers,incidence,zero,excess):
    probe=read(replay);points=read(receivers);native=read(incidence)
    by_native={(r[0],r[1],r[2],r[5]):r for r in native['rows']}
    rows=[]
    by_code=Counter()
    for d,i,c,a,z,tag,at,j,n,order,feat,time,t,bound,word,off,slot in points['proofs']:
        r=by_native[d,i,c,at]
        loops=[v[:6] for v in r[15] if v[6]]
        assert loops and all(v[0]!='final' for v in loops)
        assert not r[14] and not any(v[0]=='final' for v in r[12])
        by_code[c]+=1
        rows.append([d,i,c,tag,at,j,n,order,feat,time,t,bound,off,slot,loops])
    def later(data):
        return sum(len(r)>13 and r[12]==0 for r in data['vertices'])
    assert len(rows)==later(probe)
    return dict(indexProbe=probe['counts'],receivers=points['counts'],native=native['counts'],
                byRelease=by_code,negativeControls=dict(zero=later(read(zero)),oneExtra=later(read(excess))),
                rows=sorted(rows))


if __name__=='__main__':
    print(json.dumps(main(*sys.argv[1:]),indent=2,sort_keys=True))
