"""EXP-234. Compare reoriented view sets with the unchanged controls."""
import json
import math
import sys
from pathlib import Path

from views import VIEW, inputs, read


def mul(A,B):
    return tuple(sum(A[3*r+k]*B[3*k+c] for k in range(3)) for r in range(3) for c in range(3))


def main(root,maps):
    sample={}
    for f in inputs(root,maps):
        d=f['sha'][:8]
        if d not in {'7054cfc0','d799e9a3','7841a106','1e794aad'}:
            continue
        for s in f['streams']:
            if s['type']!='Config-N' or d in sample:
                continue
            b=s['data']
            a=b.find(VIEW)
            if a>=0:
                sample[d]=[r[6] for r in read(b,a,f['version'])]
    default=sample.pop('7054cfc0')
    rows=[]
    for d,preset in sorted(sample.items()):
        R=preset[1]
        for i in range(10):
            L=math.dist(preset[i],mul(R,default[i]))
            G=math.dist(preset[i],mul(default[i],R))
            rows.append([d,i,L,G])
    assert len(sample)==3
    assert max(r[2] for r in rows if 1<=r[1]<=8)<=1e-12
    print(json.dumps(rows,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
