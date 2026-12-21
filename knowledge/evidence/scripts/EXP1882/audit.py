from collections import Counter
from fractions import Fraction as F
from math import nextafter,inf,isfinite
from hashlib import sha256
from pathlib import Path
from struct import unpack,unpack_from
import json,sys
from mpmath import iv
from mpmath.libmp import to_rational

iv.dps=50
p=Path(sys.argv[2]);s=p.read_text(); exec(compile(s[:s.index('claimed={}')],str(p),'exec'))
def ivq(v):return iv.mpf(v.numerator)/v.denominator
def nums(data):return unpack('>'+str(len(data)//8)+'d',data)
def raw(p):
    r=bytes.fromhex(p['word'])
    assert len(r)==p['end']-p['at']
    return r
def cell(w):
    a,b=nextafter(w,-inf),nextafter(w,inf)
    if not (isfinite(w) and isfinite(a) and isfinite(b)):return None
    return (F(a)+F(w))/2,(F(w)+F(b))/2
def overlaps(a,c):
    return c is not None and a[0]<=c[1] and c[0]<=a[1]
def inside(a,c):
    return c is not None and c[0]<a[0]<=a[1]<c[1]
def polar(y,x):
    if not y or not x:return None
    return iv.atan2(y,x)
def hypotheses(P,z):
    v=z['values'];kind=z['kind']
    if kind not in ('CONE','CYLINDER','TORUS','PLANE'):return []
    O,A,X=[tuple(map(F,v[k])) for k in ('centre' if kind=='TORUS' else 'pvec','normal' if kind=='PLANE' else 'axis','x_axis')]
    Y=cross(A,X)
    if dot(A,A)!=1 or dot(A,X)!=0 or not dot(X,X)>0 or dot(X,X)!=dot(Y,Y):return []
    D=tuple(p-o for p,o in zip(P,O))
    x,y,h=[dot(D,k) for k in (X,Y,A)]
    out=[]
    def angle(role,theta):
        if theta is None:return
        for sign in (1,-1):
            for turn in (-2,-1,0,1,2):
                t=sign*theta+2*turn*iv.pi
                out.append((role,sign,turn,tuple(F(*to_rational(v)) for v in t._mpi_)))
    if kind=='PLANE':
        assert dot(X,X)==1
        return [(role,sign,0,(q*sign,q*sign)) for role,q in enumerate((x,y)) for sign in (1,-1)]
    angle(0,polar(ivq(y) if y else None,ivq(x) if x else None))
    if kind=='TORUS':
        R,r=F(v['major_radius']),F(v['minor_radius'])
        assert dot(X,X)==1 and R>r>0
        rr=x*x+y*y
        if rr and rr!=R*R and h:angle(1,iv.atan2(ivq(h),iv.sqrt(ivq(rr))-ivq(R)))
    else:out.extend((1,sign,0,(sign*h,sign*h)) for sign in (1,-1))
    return out

frames={(f['h'][:8],f['stream'],f['frame']):f for f in json.load(sys.stdin)}
C=Counter(); rows=[]
for h,i,j,c,z,g,supports,a,b,w,stream,expanded,slots in json.load(open(sys.argv[1]))['lateral']:
    f=frames[h,i,j]
    assert (f['streamDigest'],f['expandedDigest'])==(stream,expanded)
    x=next(r for r in f['C'] if r['index']==c); d=next(r for r in f['data'] if r['index']==g)
    p=x['chart'];assert p['index']==z and p['parsedXYZMatches'] and p['n']==p['chartCount']
    assert dict(f['charts'])[z]==[['INTERSECTION',c,'chart']]
    assert d['refs']==[['INTERSECTION',c,'intersection_data']] and d['type']==4
    assert [[s['index'],s['kind']] for s in x['surfaces']]==supports
    assert (a,b)==(d['values']['at'],d['values']['end']) and b-a==32*p['n']
    v=raw(d['values']); points=nums(raw(p['position']))
    tests={}
    for row in sorted({n for col in w for n,_ in col}):
        P=tuple(map(F,points[3*row:3*row+3]))
        tests[row]=[(2*s+col,sign,turn,iv) for s,surf in enumerate(x['surfaces']) for col,sign,turn,iv in hypotheses(P,surf)]
    safe=[[] for _ in range(4)]
    failures=Counter()
    for col,ww in enumerate(w):
        for n,src in ww:
            C['prior candidate words']+=1
            off=32*n+8*col; word=v[off:off+8]; want=cell(nums(word)[0]); assert want and nums(word)[0]
            options=tests[n]
            hits=[t for t in options if overlaps(t[3],want)]
            if len(hits)!=1 or hits[0][:2]!=(col,1) or not inside(hits[0][3],want):
                reason=('no overlapping cell' if not hits else 'competing hypotheses' if len(hits)>1
                        else 'wrong role or sign' if hits[0][:2]!=(col,1) else 'non-strict cell')
                failures[reason]+=1
                C[reason]+=1
                continue
            q=hits[0][3]
            other=[32*n+k*8 for k in range(4) if k!=col]
            shift=[off+k for k in (-4,-2,2,4) if 0<=off+k<=len(v)-8]
            endian=cell(nums(word[::-1])[0])
            if overlaps(q,endian) or any(overlaps(q,cell(unpack_from('>d',v,o)[0])) for o in shift+other):
                failures['shifted, endian or wrong-column reuse']+=1;continue
            C['shifted controls']+=len(shift)
            C['wrong-column controls']+=len(other)
            safe[col].append([n,src,hits[0][2]])
            C['unique role words']+=1
    for slot in slots:
        l,r=safe[2*slot:2*slot+2]
        assert not ({n for n,*_ in l}&{n for n,*_ in r})
        C['verified lateral pair']+=bool(l and r)
        if l and r:C['witnesses in certified pairs']+=len(l)+len(r)
    C['strict columns '+''.join(str(c) for c,l in enumerate(safe) if l)]+=1
    rows.append([h,i,j,c,z,g,a,b,safe,dict(failures),slots])
print(json.dumps({'counts':C,'records':rows},sort_keys=True,separators=(',',':')))
