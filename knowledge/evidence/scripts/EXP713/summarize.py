"""Compare the standalone frames, prior probe witnesses and native loops."""
from collections import Counter
import json
from pathlib import Path
import sys


def read(path):
    return json.loads(Path(path).read_text())


def main(frames,probe,native):
    table=read(frames)
    prior={(r[0],r[1],r[4],r[11]) for r in read(probe)['rows']}
    geometry={(r[0],r[1],r[5]):r for r in read(native)['rows']}
    counters=Counter()
    rows=[]
    for r in table['rows']:
        d,i,c,a,z,q,p,j,n,t,e,long,roles,own,ctx,av,off,slot,named,planes=r
        g=geometry.get((d,i,p))
        supported=[x[:6] for x in g[15] if x[6]] if g else []
        counters[f'structural.{c}']+=1
        previous=(d,i,p,e) in prior
        if previous:
            prior.remove((d,i,p,e))
            counters['priorDiagnosticConfirmed']+=1
        if supported:
            assert g and not any(x[0]=='final' for x in g[12]) and not g[14]
            counters[f'native.{c}']+=1
            counters['newNativeWithoutDiagnostic']+=not previous
        rows.append([d,i,c,q,p,t,e,long,roles,own,ctx,av,off,slot,named,planes,supported])
    assert not prior
    counters['distinctStructuralFiles']=len({r[0] for r in rows})
    counters['distinctNativeFiles']=len({r[0] for r in rows if r[-1]})
    return dict(frameCounts=table['counts'],forms=table['forms'],nativeCounts=read(native)['counts'],
                counts=counters,rows=rows)


if __name__=='__main__':
    print(json.dumps(main(*sys.argv[1:]),sort_keys=True,indent=2))
