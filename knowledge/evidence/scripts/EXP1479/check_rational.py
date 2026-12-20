"""Bound the geometric effect of rounding exact rational control points."""
from fractions import Fraction
from hashlib import sha256
import json
import math
from pathlib import Path
import struct
import sys

f=lambda h:Fraction(struct.unpack('<d',bytes.fromhex(h))[0])


def ceil_sqrt(q):
    p,k=q.numerator,q.denominator
    n=math.isqrt(p//k)
    return n if n*n*k==p else n+1


for line in Path(sys.argv[1]).open():
    row=json.loads(line)
    if 'reason'in row:
        print(json.dumps(row,separators=(',',':')))
        continue
    proof={k:row[k]for k in ('h','code','group','node','archiveIndex','kind','grid','degrees','dim','counts')}
    normalized=0
    maximum=Fraction(0)
    totalXYZ=0
    for r in row['words']:
        w=f(r['w'])
        assert w>0
        e=[]
        for x,p in zip(r['stored'],r['rounded']):
            z=f(p)-f(x)/w
            e.append(z*z)
            normalized+=z!=0
            totalXYZ+=1
        maximum=max(maximum,sum(e))
    assert totalXYZ==proof['counts']['xyz']
    assert totalXYZ>=normalized>=proof['counts']['changed']
    proof['normalizedCoordinatesChangedMathematically']=normalized
    proof['entireDomainControlBoundZeptounits']=ceil_sqrt(maximum*10**42)
    proof['sourceGeometryHash']=sha256(json.dumps([row['words'],row['K']],separators=(',',':')).encode()).hexdigest()
    print(json.dumps(proof,separators=(',',':')))
