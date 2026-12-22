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
                failed=tuple(x for x in roles if dirs.get(x) in ('above','below'))
                whole={k for ax in row['axes'] for k,z in ax['positions'].items() if z[end][0] in ('above','below')}
                if whole not in ({'original'},{'canonical','original'}):continue
                if failed in (('original',),('canonical','original')):
                    rowsByAxis[j,end]=dirs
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

def order_items(D):
    unique=sorted(set(D.values()))
    return [sorted(k for k,q in D.items() if q==value) for value in unique]

def prove(A,p,n,K,T,C,P,end,dirs):
    k=A['knots']['words'];m=A['mults'];N=A['nVerts'];d=A['degree'];nK=A['nKnots']
    assert len(k)==len(m) and all(x==0 for x in m[nK:])
    assert all(0<x<=d+1 for x in m[:nK])
    J=[word(x) for x,c in zip(k[:nK],m[:nK]) for _ in range(c)]
    assert len(J)==N+d+1
    b={'canonical':(J[d],J[N]),'countedHull':(J[0],J[-1])}
    for a in ('original','extended'):
        b[a]=tuple(map(word,A[a]['words']))
    t0=word(T[end]);other=word(T[1-end]);value=P[end]
    out=dict(surfaceDegree=d,surfacePeriodic=A['periodic'],surfaceClosed=A['closed'],curveDegree=p,curveControls=n,
        surfaceDeclaredKnots=nK,surfaceListedKnotSlots=len(k),surfaceLowerMultiplicity=m[0],surfaceUpperMultiplicity=m[nK-1],
        roleOrder=order_items({key+' '+a:x for key,z in b.items() for a,x in zip(('low','high'),z)}|{'saved end':value}),
        roleChecks=axis(A,P)['positions'],
        extendedBeyondCountedHull={
            'low':band(J[0]-b['extended'][0]) if b['extended'][0]<J[0] else None,
            'high':band(b['extended'][1]-J[-1]) if b['extended'][1]>J[-1] else None},
        _excess=max(b['original'][0]-value,value-b['original'][1]))
    if t0==other:return out|dict(interval={'state':'zero trim width'})
    sign=1 if other>t0 else -1; S=list(map(word,K)); D=list(map(word,C))
    i,=[i for i in range(p,n) if (S[i]<=t0<S[i+1] if sign==1 else S[i]<t0<=S[i+1])]
    width=min(abs(other-t0),abs(S[i+(sign==1)]-t0))
    assert width>0
    out['inwardSpanIndex']=i
    for trial in range(201):
        cut=t0+sign*width*Q(1,2**trial);t=tuple(sorted((t0,cut)))
        v=de_boor_box(list(map(exact,C)),list(map(exact,K)),p,i,t)
        if p==1:
            a,c=S[i:i+2]
            def linear(q):
                return ((c-q)*D[i-1]+(q-a)*D[i])/(c-a)
            assert linear(t0)==value
            actual=tuple(sorted((linear(t0),linear(cut))))
            assert v[0]<=actual[0]<=actual[1]<=v[1]
            v=actual
        recorded={}
        for k,(lo,hi) in b.items():
            if v[1]<lo:recorded[k]='strictly below'
            elif v[0]>hi:recorded[k]='strictly above'
            elif v[0]>lo and v[1]<hi:recorded[k]='strictly inside'
            elif v[0]>=lo and v[1]<=hi:recorded[k]='inside or on'
            elif v==(value,value):recorded[k]='point repeat'
            else:recorded[k]='not uniformly classified'
        if all((recorded[k]=='strictly '+d if d in ('above','below','inside') else recorded[k] in ('strictly inside','inside or on')) for k,d0 in dirs.items() for d in ('inside' if d0=='interior' else d0,)):
            assert ('countedHull' in recorded)
            gaps={}
            for role,(lo,hi) in b.items():
                mark=recorded[role]
                delta=(lo-v[1],lo-v[0]) if mark=='strictly below' else (v[0]-hi,v[1]-hi) if mark=='strictly above' else None
                if delta is not None:
                    gaps[role]=[band(delta[0])[0],band(delta[1])[1]]
            if dirs['canonical']=='below':
                assert v[1]<J[0] and b['extended'][0]<v[0] and out['extendedBeyondCountedHull']['low']
            out['interval']=dict(state='certified',relativeWidthPower=-trial,widthBand=band(abs(cut-t0)),roles=recorded,gapBands=gaps)
            break
    else:
        out['interval']=dict(state='no uniformly classified positive interval at tested cuts')
    return out

old=json.load(open(sys.argv[1]))
want=scope(old['rows'])
assert len({(h,e,f,i) for (h,e,f),(_, tests) in want.items() for j,i in tests})==38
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
            for (j,end),dirs in sorted(tests.items()):
                rows.append(dict(h=f['h'],code=f['code'],edge=e['edge'],fin=v['fin'],host=v['host'],axis='UV'[j],
                    end=end,relations=dirs,**prove(A[j],p,n,K,T,C[j::2],[x[j] for x in P],end,dirs)))
assert not want
import collections
results=collections.defaultdict(list)
for r in rows:
    if r['relations']['canonical'] not in ('above','below'):
        results[r['axis']].append(r)
for aa,subset in results.items():
    biggest=max(x['_excess'] for x in subset)
    for r in subset:
        r['largestOriginalOnlyOnAxis']=r['_excess']==biggest
for r in rows:
    del r['_excess']
rows.sort(key=lambda r:tuple(r[k] for k in ('h','edge','fin','end','axis')))
print(json.dumps(rows,sort_keys=True,separators=(',',':')))
