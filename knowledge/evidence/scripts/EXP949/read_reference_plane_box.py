"""EXP-949. Check the stored box fields without reading a display list."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import math
import re
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP170'))
from names import inputs

NAME=b'moTransRefPlaneData_c'
TAG=struct.pack('<3H',65535,1,len(NAME))+NAME
TOL=1e-12
C=json.loads((BASE/'EXP941/checked-grid.json').read_text())['sources']
CONTROLS={v['file']:v for v in C}


def check(b,q):
    if q+105>len(b):
        return None
    v=struct.unpack_from('<10d',b,q+25)
    centre,high,low=v[:3],v[3:6],v[6:9]
    if not all(math.isfinite(x) and abs(x)<1e6 for x in v) or any(a<b for a,b in zip(high,low)):
        return None
    diag=math.dist(high,low)
    p=tuple((a+b)/2 for a,b in zip(high,low))
    return [diag,math.dist(p,centre),abs(diag/2-v[-1]),v[-1]]


def run(root,maps):
    rows=[]
    control=[]
    seen=set()
    by=defaultdict(Counter)
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if h in seen:
            continue
        seen.add(h)
        for s in f['streams']:
            if s['type']!='Config-N':
                continue
            b=s['data']
            for m in re.finditer(re.escape(TAG),b):
                q=m.end()
                Q=check(b,q)
                counts=by[c]
                counts['rows']+=1
                if Q is None:
                    counts['unorderedOrNonfinite']+=1
                    rows.append(dict(file=h,code=c,stream=s['id'],body=q,admitted=False,ordered=False))
                    continue
                g,e,r,hf=Q
                ok=e<=TOL and r<=TOL and g>0
                counts['centresMatch']+=e<=TOL
                counts['halfDiagonalsMatch']+=r<=TOL
                counts['admitted']+=ok
                alts={}
                if ok:
                    for k in (-4,-2,2,4):
                        V=check(b,q+k)
                        hit=V is not None and V[0]>0 and max(V[1:3])<=TOL
                        alts[str(k)]=hit
                        counts['shift'+str(k)]+=hit
                rows.append(dict(file=h,code=c,stream=s['id'],body=q,admitted=ok,ordered=True,
                    centreError=e,halfDiagonalError=r,alternate=alts))
                if h in CONTROLS:
                    s0=CONTROLS[h]
                    control.append(dict(file=h,code=c,fixture=s0['key'],offset=q+97,
                         versusNativeDiagonal=abs(2*hf-s0['diagonalMetres']),
                         halfDiagonalBits=b[q+97:q+105].hex()))
    return dict(checkedParts=len(seen),totals=sum(by.values(),Counter()),bySaveCode=by,
                rows=sorted(rows,key=lambda r:(r['file'],r['stream'])),
                controls=sorted(control,key=lambda r:(r['code'],r['fixture'])))


if __name__=='__main__':
    print(json.dumps(run(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
