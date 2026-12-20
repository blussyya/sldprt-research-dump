"""Check correctly rounded sample angles; leave curve geometry and turn open."""
from collections import Counter
from fractions import Fraction as F
import json
from math import isfinite, inf, nextafter
from struct import unpack
import sys
from mpmath import iv
from mpmath.libmp import to_rational
iv.dps=int(sys.argv[1])
assert iv.dps in (80,140)


def full_words(r):
    q=bytes.fromhex(r['word'])
    assert len(q)==r['end']-r['at'] and len(q)%8==0
    return q


def words(q):
    items=unpack('>'+str(len(q)//8)+'d',q)
    assert all(isfinite(v) for v in items)
    return items


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def cross(a,b):
    return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))


def dyadic_iv(n):
    return iv.mpf(n.numerator)/n.denominator


def exactly_round(interval,stored):
    # Compare the interval's backed binary endpoints to the exact dyadic
    # midpoints of the stored float's rounding bin. Exclude midpoint ties.
    lo,hi=(F(*to_rational(a)) for a in interval._mpi_)
    lower=(F(nextafter(stored,-inf))+F(stored))/2
    upper=(F(nextafter(stored,inf))+F(stored))/2
    return lower<lo<=hi<upper

rows=[]; C=Counter(); layouts=Counter(); seen=0
for f in json.load(sys.stdin):
    by={r['index']:r for r in f['C']}
    for d in f['data']:
        assert len(d['refs'])==1 and d['refs'][0][0::2]==['INTERSECTION','intersection_data']
        r=by[d['refs'][0][1]]
        assert r['chart']['parsedXYZMatches']
        if d['type']!=4:continue
        seen+=1
        chart=words(full_words(r['chart']['position']))
        vals=full_words(d['values']); values=words(vals)
        assert len(chart)==3*r['chart']['chartCount'] and len(values)>=4*len(chart)//3
        for slot,s in enumerate(r['surfaces']):
            kind=s['kind']
            if kind not in ('CYLINDER','CONE'):
                continue
            v=s['values']; o=tuple(F(x)for x in v['pvec']); a=tuple(F(x)for x in v['axis'])
            x=tuple(F(x)for x in v['x_axis']); y=cross(a,x)
            scale2=dot(x,x)
            if dot(a,a)!=1 or dot(a,x)!=0 or not scale2>0 or scale2==1 or dot(y,y)!=scale2:
                C[kind,'outsideEqualNonunitTransverseFamily']+=len(chart)//3
                continue
            assert set(s['raw'])=={'pvec','axis','x_axis'}
            for j in range(len(chart)//3):
                u=tuple(F(i)-b for i,b in zip(chart[3*j:3*j+3],o))
                x1,y1=dot(u,x),dot(u,y)
                col=2*slot
                off=(4*j+col)*8
                # Axes-aligned and zero angles do not separate directions.
                if not x1 or not y1:continue
                want=values[4*j+col]
                if not 0<abs(want)<16:continue
                C[kind,'eligible']+=1
                th=iv.atan2(dyadic_iv(y1),dyadic_iv(x1))
                found=[]
                for sense in (1,-1):
                    for turn in (-2,-1,0,1,2):
                        if exactly_round(sense*th+turn*(2*iv.pi),want):
                            found.append((sense,turn))
                if len(found)!=1:continue
                sense,turn=found[0]
                comparison=sense*th+turn*(2*iv.pi)
                raw=vals[off:off+8]
                field=tuple(i for i,u in enumerate(values[4*j:4*j+4]) if u==want)
                C[kind,'rounded']+=1
                if field!=(col,):C[kind,'ambiguousColumn']+=1;continue
                shifts=[off+s for s in (-4,-2,2,4) if 0<=off+s<=len(vals)-8]
                shifted=sum(vals[a:a+8]==raw for a in shifts)
                endian=raw==raw[::-1]
                if shifted or endian:
                    C[kind,'rawControlFailed']+=1;continue
                C[kind,'positive']+=1
                C[kind,'shiftedControls']+=len(shifts)
                layouts[kind,slot,sense,turn]+=1
                rows.append([f['h'],f['stream'],f['frame'],r['index'],s['index'],d['index'],
                             slot,j,kind,sense,turn,d['values']['at']+off,len(shifts),
                             f['streamDigest'],f['expandedDigest']])
print(json.dumps(dict(counts=[[list(k),v]for k,v in sorted(C.items())],
                      layouts=[[list(k),v]for k,v in sorted(layouts.items())],
                      checkedCurves=seen,rows=rows),
                 sort_keys=True,separators=(',',':')))
