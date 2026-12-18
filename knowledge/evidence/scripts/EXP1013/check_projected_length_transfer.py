"""Compare the two measurement fields on the earlier attachment fixtures."""
from collections import Counter,defaultdict
import json
import lzma
import math
from pathlib import Path
import struct
import sys

B=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(B/'EXP183'))
from arrays import inputs

root,maps,source=map(Path,sys.argv[1:])
W=defaultdict(list)
for r in json.loads(lzma.decompress(source.read_bytes()))['rows']:
    if r['width']==310 and r['secondUnit']:
        W[r['file'],r['stream']].append(r)

def vec(b,a):
    return struct.unpack_from('<3d',b,a)

T=1e-9
C=defaultdict(Counter)
R=[]
for f in inputs(root,maps):
    for s in f['streams']:
        i,b=s['id'],s['data']
        for row in W.pop((f['sha'],i),()):
            q=row['endOfStrings']
            assert f['version']==row['code']
            a,A,z,Z=[vec(b,q+j)for j in (56,80,104,128)]
            if a!=A or z!=Z or math.dist(a,z)<=1e-12:
                continue
            d=tuple(y-x for x,y in zip(a,z))
            axis=vec(b,q+194)
            assert abs(math.hypot(*axis)-1)<=1e-12
            projected=abs(sum(x*y for x,y in zip(d,axis)))
            m=struct.unpack_from('<d',b,q+40)[0]
            v=struct.unpack_from('<d',b,q+274)[0]
            assert math.isfinite(m)and math.isfinite(v)
            C0=C['zeroFirstValue'if m==0 else 'nonzeroFirstValue']
            C0['records']+=1
            C0['fromEarlierRepeatedDistanceTest']+=row['repeatedEndpoints']
            C0['firstMatchesProjection']+=abs(m-projected)<=T
            C0['laterMatchesProjection']+=abs(v-projected)<=T
            C0['shiftedProjectControl']+=abs(v-projected-1e-6)<=T
            C0['laterShiftedTwoBytes']+=any(abs(struct.unpack_from('<d',b,q+274+h)[0]-projected)<=T for h in(-2,2))
            R.append(dict(file=f['sha'],stream=i,code=f['version'],at=q,projectedMetres=projected,
                          firstValue=m,laterValue=v,firstErrorMetres=abs(m-projected),laterErrorMetres=abs(v-projected)))
assert not W
print(json.dumps(dict(counts=C,rows=sorted(R,key=lambda r:(r['file'],r['stream'],r['at']))),indent=1))
