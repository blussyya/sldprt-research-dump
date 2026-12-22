from pathlib import Path
import sys

S, E, T = map(Path, sys.argv[1:4])
p = E / 'check.py'
head = p.read_text().split('\nassertions()')[0]
exec(compile(head, str(p), 'exec'), globals())
assertions()
r, = json.loads((T / 'net').read_bytes())
a, = r['cases']
c0 = next(q for q in json.loads((E/'proof.json').read_bytes()) if q['group']=='net')
assert all(c0[k]==r[k] for k in ('h','group','config','code','streamDigest','digest'))
o,=c0['rows']
assert o['identity']==[a[k] for k in ('id','chart','count','endOffset','limitOffset')]
assert o['directEdge']==a['edge'] and all(b['matchesChartSupport'] for b in o['finSupportChecks'])
assert all(f['support'] in [s[0] for s in a['support']] for f in a['faces'])


def literal(s):
    return [tuple(x for x,_ in t) for t in parse(s[2],exact)]


def diff(a,b):
    return tuple(x-y for x,y in zip(a,b,strict=True))


def inner(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))


def cross(u,v):
    return tuple(u[i-2]*v[i-1]-u[i-1]*v[i-2] for i in range(3))


def sg(a):
    return (a>0)-(a<0)


CH, A, (R,) = literal(a['support'][0])
CO, D, (r0,), (S0,), (C0,) = literal(a['support'][1])
V = cross(A,D)
frame = (D,V,A)
assert all(all(x in (-1,0,1) for x in u) and inner(u,u)==1 for u in frame)
assert all(inner(x,y)==0 for i,x in enumerate(frame) for y in frame[i+1:])
K,L,H = [inner(diff(CH,CO),t) for t in frame]
b = S0/C0
assert R>0 and r0>0 and S0 and C0>0 and L


def at_offset(box,e):
    a=dot(box,tuple((n,n) for n in e))
    o=inner(CH,e)
    return minus(a,(o,o))


def gentle_sqrt(span,sign):
    l,u=span
    if u<0:return None
    low=root((l,l))[0] if l>0 else Q(0)
    high=root((u,u))[1] if u>0 else Q(0)
    return (low,high) if sign>0 else (-high,-low)


def yrange(x,sign):
    return gentle_sqrt(minus((R*R,R*R),square(x)),sign)


def zrange(x,y,sign):
    rad=plus((r0,r0),times((b,b),plus((K,K),x)))
    assert rad[0]>0
    value=gentle_sqrt(minus(square(rad),square(plus((L,L),y))),sign)
    return minus(value,(H,H)) if value is not None else None


def overlap(x,y):
    if x is None or y is None:return None
    a,b=common([x],[y])[0]
    return (a,b) if a<=b else None


def strict(x,y):
    return y[0]<x[0]<=x[1]<y[1]


def candidates(box):
    x,y,z=box
    result = []
    for sy,sz in [(m,n) for m in (-1,1) for n in (-1,1)]:
        for which in ('original','swapped'):
            X,Y=(x,y) if which=='original' else (y,x)
            def depend(X):
                lo=yrange(X,sy)
                if not overlap(lo,Y):
                    return ['cylinder excluded',0]
                inter=overlap(lo,Y)
                xc,yc=(X,inter) if which=='original' else (inter,X)
                if not overlap(zrange(xc,yc,sz),z):
                    return ['cone excluded',0]
                P=(X[0]+X[1])/2
                q=yrange((P,P),sy)
                if not q or not strict(q,Y):
                    return None
                xf,yf=((P,P),q) if which=='original' else (q,(P,P))
                w=zrange(xf,yf,sz)
                if w and strict(w,z):
                    return ['strict joint witness',0]
                return None
            status=depend(X)
            if status:
                result.append([which,sy,sz,*status])
                continue
            queue=[(X,0)]
            n=0
            seen=set()
            found=False
            while queue and n<255:
                i,k=queue.pop()
                n+=1
                st=depend(i)
                if st and st[0]=='strict joint witness':
                    result.append([which,sy,sz,st[0],n])
                    found=True
                    break
                if st:
                    seen.add(st[0])
                elif k>=10:
                    seen.add('withheld')
                else:
                    mid=(i[0]+i[1])/2
                    queue.extend([((i[0],mid),k+1),((mid,i[1]),k+1)])
            if not found:
                if queue or 'withheld' in seen:
                    lbl='unresolved'
                else:
                    lbl='covered exclusions'
                result.append([which,sy,sz,lbl,n])
    return result



def polynomial(coeff,t):
    a0,a1,a2=coeff
    return a0+a1*t+a2*t*t


def radius_minus_lateral(sign):
    X=r0+b*K
    return (X+b*R-sign*L, sign*2*R, X-b*R-sign*L)


def real_positive_roots(coeff):
    A,B,C=coeff
    if not C:
        if not B:return []
        v=-A/B
        return [(v,v)] if v>0 else []
    d=B*B-4*A*C
    if d<0:return []
    u=sqrt_rational(d) if d else (Q(0),Q(0))
    out=[]
    for sign in (-1,1):
        rr=div(plus((-B,-B),times(u,(Q(sign),Q(sign)))),(2*C,2*C))
        if rr[1]<=0:continue
        assert rr[0]>0
        out.append(rr)
    return sorted(set(out))


def ordinal(cage,roots):
    for i in range(len(roots)+1):
        if (i==0 or cage[0]>roots[i-1][1]) and (i==len(roots) or cage[1]<roots[i][0]):
            return i
    return None


factor=[radius_minus_lateral(sign) for sign in (1,-1)]
roots=sorted((a,b,j) for j,q in enumerate(factor) for a,b in real_positive_roots(q))
assert all(a>0 for a,_,_ in roots) and all(b<c for (_,b,_),(c,_,_) in zip(roots,roots[1:]))
q0=(r0+b*K-b*R,r0+b*K+b*R)
assert min(q0)>0
tref=[(roots[0][0]/2 if roots else Q(1))]
tref+=[(u+v)/2 for (_,u,_),(v,_,_) in zip(roots,roots[1:])]
if roots:tref.append(roots[-1][1]+1)
intervals=[[sg(polynomial(f,t)) for f in factor] for t in tref]
assert all(0 not in row for row in intervals)
for u,v,j in roots:
    assert not u==v or polynomial(factor[j],u)==0
    assert u==v or polynomial(factor[j],u)*polynomial(factor[j],v)<=0
    assert polarity(plus((factor[j][1],factor[j][1]),times((2*factor[j][2],2*factor[j][2]),(u,v))))
    assert polarity(plus((factor[1-j][0],factor[1-j][0]),
                         plus(times((factor[1-j][1],factor[1-j][1]),(u,v)),
                              times((factor[1-j][2],factor[1-j][2]),square((u,v))))))
assert sum(m!=n for m,n in zip(intervals,intervals[1:]))==len(roots)
roots_digest=sha256(json.dumps([[str(x),str(y),j] for x,y,j in roots],separators=(',',':')).encode()).hexdigest()

rows=[]
uv=[]
for role, observed in [(f'chart row {i}',s) for i,s in enumerate(a['chartXYZ'])]+[('last LIMIT',a['observations'][1]),
                                      *[(f'actual FIN {f["fin"]}',f['words']) for f in a['faces']]]:
    raw=parse([observed],cell)[0]
    model=[at_offset(raw,e) for e in frame]
    Q0=parse([observed],exact)[0]
    C=candidates(model)
    signs=[describe(point_geom(Q0,s,exact)) for s in a['support']]
    boxX,boxY,_=model
    den=plus((R,R),boxX)
    assert den[0]>0 and boxY[1]<0
    param=div(minus((Q(0),Q(0)),boxY),den)
    interval=ordinal(param,roots)
    if any(v[3]=='strict joint witness' for v in C) and interval is not None:
        assert intervals[interval][0]*intervals[interval][1]>0
    uv.append(param)
    rows.append(dict(role=role,literal=signs,modelVerdicts=C,cylinderHalfCircleInterval=interval,
                    axialBranchSign=polarity(plus(model[2],(H,H)))))
assert len(rows)==10 and all(x['literal'][0][0]!=0 and x['literal'][1][0]!=0 for x in rows[-2:])
both_positive=sum(v[0]*v[1]>0 for v in intervals)
merged=(min(x[0] for x in uv),max(x[1] for x in uv))
assert len(roots)==1 and both_positive==1 and ordinal(merged,roots)==0
assert all(x['axialBranchSign']==1 for x in rows[:2]) and all(x['axialBranchSign']==-1 for x in rows[3:5])
assert all(all(t[3]!='unresolved' for t in x['modelVerdicts']) for x in rows)
strict_roles=[x['role'] for x in rows if any(z[3]=='strict joint witness' for z in x['modelVerdicts'])]
assert strict_roles==['chart row 0','chart row 1','chart row 3','chart row 4','actual FIN 51']
print(json.dumps(dict(h=r['h'],code=r['code'],stream=r['streamDigest'],frame=r['digest'],edge=a['edge'],
  chart=a['chart'],radicandFactorSigns=intervals,observedBoxesWithinSinglePositiveInterval=True,radicalBoundaryRoots=len(roots),radicalRootDigest=roots_digest,supports=[s[:2] for s in a['support']],axesExactPerpendicular=True,axesSkew=True,rows=rows),
  sort_keys=True,separators=(',',':')))
