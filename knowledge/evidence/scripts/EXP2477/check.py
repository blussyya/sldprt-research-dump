import json,sys,struct
from pathlib import Path
from math import nextafter,inf
from fractions import Fraction as Q
from uv import at,word,band,axis

def cell(w):
    x=struct.unpack('>d',bytes.fromhex(w))[0]
    return (Q(nextafter(x,-inf))+Q(x))/2,(Q(nextafter(x,inf))+Q(x))/2

def exact(w):return (word(w),word(w))

def difference(a,b):return a[0]-b[1],a[1]-b[0]

def de_boor_box(C,K,p,i,t):
    d=list(C[i-p:i+1])
    for r in range(1,p+1):
        for j in range(p,r-1,-1):
            k=i-p+j
            l,h=difference(K[k+p-r+1],K[k])
            assert l>0
            a,b=difference(t,K[k])
            u=[x/y for x in (a,b) for y in (l,h)]
            u=max(0,min(u)),min(1,max(u))
            assert u[0]<=u[1]
            d[j]=min((1-v)*d[j-1][0]+v*d[j][0] for v in u),max((1-v)*d[j-1][1]+v*d[j][1] for v in u)
    return d[p]

def scope(rows):
    result={}
    for row in rows:
        if row['group']!='original' or row['state']!='compared':
            continue
        rowsByAxis={}
        for j,a in enumerate(row['axes']):
            for end in range(2):
                dirs={k:z[end][0] for k,z in a['positions'].items()}
                if set(dirs)==set(roles) and set(dirs.values()) <= {'above','below'}:
                    assert len(set(dirs.values()))==1
                    rowsByAxis[j,end]=next(iter(dirs.values()))
        if rowsByAxis:
            result[row['h'],row['edge'],row['fin']]=row,rowsByAxis
    return result

roles=('canonical','original','extended')

def inputs(v):
    s=v['surfaceInput']
    assert v['actualHostIdentity'] and not any(s['special']) and not v['rational'] and not v['periodic']
    b=v['checkInput'];p=v['degree'];n=v['controls']
    k=b['knots'];m=b['multiplicity'];T=[x['word'] for x in v['parameters']]
    assert len(k)==len(m)==v['declaredKnots'] and all(0<c<=p+1 for c in m)
    assert all(word(x)<word(y) for x,y in zip(k,k[1:]))
    K=[x for x,c in zip(k,m) for _ in range(c)]
    X=b['controls'];C=list(zip(map(word,X[::2]),map(word,X[1::2])));S=list(map(word,K))
    assert len(K)==n+p+1 and len(C)==n
    P=[]
    for w in T:
        t=word(w)
        vals={at(C,S,p,i,t)[0] for i in range(p,n) if S[i]<=t<=S[i+1] and S[i]<S[i+1]}
        assert len(vals)==1
        P.append(vals.pop())
    return s['axes'],p,n,K,T,X,P

def signed(a,b,side):
    return difference(a,b) if side=='above' else difference(b,a)

def prove(A,p,n,K,T,C,P,end,side):
    assert not A['periodic']
    k=A['knots']['words'];m=A['mults'];N=A['nVerts'];d=A['degree'];nK=A['nKnots']
    assert len(k)==len(m) and all(x==0 for x in m[nK:])
    J=[x for x,c in zip(k[:nK],m[:nK]) for _ in range(c)]
    assert len(J)==N+d+1
    upper=int(side=='above')
    U=[J[N if upper else d],A['original']['words'][upper],A['extended']['words'][upper]]
    O=[J[d if upper else N],A['original']['words'][1-upper],A['extended']['words'][1-upper]]
    t0=word(T[end]);other=word(T[1-end])
    if other==t0:return dict(state='zero-width literal trim')
    sign=1 if other>t0 else -1
    def pick(i):
        one,two=map(word,K[i:i+2])
        return (one<=t0<two if sign==1 else one<t0<=two)
    choose=[i for i in range(p,n) if pick(i)]
    if not choose:return dict(state='no positive clipped piece')
    i,=choose
    width=min(abs(other-t0),abs(word(K[i+(sign==1)])-t0))
    assert width>0
    assert p==1
    c0,c1=map(word,C[i-1:i+1])
    a,b=map(word,K[i:i+2])
    def linear(t):
        return ((b-t)*c0+(t-a)*c1)/(b-a)
    assert linear(t0)==P[end]
    hull=(min(cell(C[i-1])[0],cell(C[i])[0]),max(cell(C[i-1])[1],cell(C[i])[1]))
    hullLower=[signed(hull,cell(h),side)[0] for h in U]
    touching=None
    if not any(hullLower):
        cs=[cell(C[k]) for k in (i-1,i)]
        us=[cell(w) for w in U]
        point=hull[0 if upper else 1]
        touching=all(point==c[0 if upper else 1] for c in cs) and all(
            point==u[1 if upper else 0] for u in us)
        if touching:
            assert all(signed((point,point),exact(w),'below' if upper else 'above')[1]<0 for w in O)
    out={}
    for get,mode in [(exact,'literal'),(cell,'independentCells')]:
        kc=list(map(get,K));cc=list(map(get,C));tc=get(T[end]);oc=get(T[1-end]);limit=list(map(get,U))
        if any(kc[l][1]>=kc[l+1][0] for l in range(len(K)-1) if K[l]!=K[l+1]):
            out[mode]=dict(state='distinct knot order not fixed under cells')
            continue
        for j in range(201):
            cut=t0+sign*width*Q(1,2**j)
            if sign==1:
                base=tc[1]<cut<=min(oc[0],kc[i+1][0]) and cut>=kc[i][1]
                unconditional=tc[0]>=kc[i][1]
            else:
                base=tc[0]>cut>=max(oc[1],kc[i][1]) and cut<=kc[i+1][0]
                unconditional=tc[1]<=kc[i+1][0]
            if not base:continue
            domain=(min(cut,tc[0]),max(cut,tc[1]))
            u=de_boor_box(cc,kc,p,i,domain)
            if mode=='literal':
                extrema=sorted((linear(t0),linear(cut)))
                assert u[0]<=extrema[0]<=extrema[1]<=u[1]
                u=extrema
            gaps=[signed(u,h,side) for h in limit]
            if min(x[0] for x in gaps)<=0:continue
            # A certificate must not also satisfy the reversed signed test.
            opposite=[signed(u,get(h),'below' if upper else 'above') for h in O]
            assert all(g[1]<0 for g in opposite)
            out[mode]=dict(state='outside interval certified',relativeWidthPower=-j,
                minimumWidthBand=band(min(abs(cut-v) for v in tc)),
                gapBands={s:[band(l)[0],band(h)[1]] for s,(l,h) in zip(roles,gaps)},
                conditionalOnTrimInPiece=not unconditional,oppositeSignedControlsRejected=3)
            break
        else:
            out[mode]=dict(state='no certified positive-width interval at tested cuts')
    return dict(state='positive clipped piece',degree=p,controlCount=n,expandedSpanIndex=i,
        towardsIncreasingParameter=sign==1,availablePieceWidthBand=band(width),
        independentControlHullLowerSigns=dict(zip(roles,[(x>0)-(x<0) for x in hullLower])),
        commonClosedCellContactWithFixedCurveKnots=touching,
        certificates=out)

old=json.load(open(sys.argv[1]))
want=scope(old['rows'])
assert len({(h,e,f,i) for (h,e,f),(_, tests) in want.items() for j,i in tests})==43
if len(sys.argv)==2:
    print(json.dumps(sorted({h for h,_,_ in want})))
    sys.exit()

prior={r['h']:r for r in json.load(open(sys.argv[2]))}
rows=[]
for f in json.load(sys.stdin):
    old=prior[f['h']]
    assert all(f[k]==old[k] for k in ('group','cfg','code','stream','expandedDigest'))
    byedge={x['edge']:x for x in old['edges']}
    for e in f['edges']:
        for v in e['terms']:
            k=f['h'],e['edge'],v['fin']
            if k not in want:continue
            claimed,tests=want.pop(k)
            earlier=byedge[e['edge']]
            assert all(e[k]==earlier[k] for k in ('body','literalPrimary')) and e['literalPrimary']['value']==0
            assert {k:x for k,x in v.items() if k not in ('checkInput','surfaceInput')} in earlier['terms']
            assert v['host']==claimed['host']
            A,p,n,K,T,C,P=inputs(v)
            for j in range(2):
                assert axis(A[j],[x[j] for x in P])==claimed['axes'][j]
            for (j,end),side in sorted(tests.items()):
                rows.append(dict(h=f['h'],code=f['code'],edge=e['edge'],fin=v['fin'],host=v['host'],axis='UV'[j],
                    end=end,side=side,**prove(A[j],p,n,K,T,C[j::2],[x[j] for x in P],end,side)))
assert not want
rows.sort(key=lambda r:tuple(r[k] for k in ('h','edge','fin','end','axis')))
print(json.dumps(rows,sort_keys=True,separators=(',',':')))
