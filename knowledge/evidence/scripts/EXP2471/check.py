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

def inputs(v):
    a=v['surfaceInput'];assert v['actualHostIdentity'] and not any(a['special']) and not v['rational'] and not v['periodic']
    q=v['checkInput'];p=v['degree'];n=v['controls']
    k=q['knots'];m=q['multiplicity']
    assert len(k)==len(m)==v['declaredKnots']
    assert all(cell(x)[1]<cell(y)[0] for x,y in zip(k,k[1:]))
    K=[x for x,c in zip(k,m) for _ in range(c)]
    W=q['controls'];C=list(zip(map(word,W[::2]),map(word,W[1::2])))
    assert len(K)==n+p+1 and len(C)==n
    T=[a['word'] for a in v['parameters']]
    S=[word(k) for k in K]
    P=[]
    for w in T:
        t=word(w)
        vals={at(C,S,p,i,t)[0] for i in range(p,n) if S[i]<=t<=S[i+1] and S[i]<S[i+1]}
        assert len(vals)==1
        P.append(vals.pop()[0])
    return a['axes'][0],p,n,K,T,W[::2],P

def prove(v,end):
    A,p,n,K,T,C,P=inputs(v)
    assert not A['periodic']
    k=A['knots']['words'];m=A['mults'];N=A['nVerts'];d=A['degree'];nK=A['nKnots']
    assert len(k)==len(m) and all(m[i]==0 for i in range(nK,len(m)))
    assert all(cell(x)[1]<cell(y)[0] for x,y in zip(k[:nK],k[1:nK]))
    J=[x for x,c in zip(k[:nK],m[:nK]) for _ in range(c)]
    assert len(J)==N+d+1
    labels=['canonical','original','extended']
    U=[J[N],A['original']['words'][1],A['extended']['words'][1]]
    assert all(P[end]>word(u) for u in U)
    t0=word(T[end]);other=word(T[1-end]);sign=1 if other>t0 else -1
    assert other!=t0
    def pick(i):
        one,two=map(word,K[i:i+2])
        return (one<=t0<two if sign==1 else one<t0<=two)
    i,=[i for i in range(p,n) if pick(i)]
    width=min(abs(other-t0),abs(word(K[i+(sign==1)])-t0))
    assert width>0
    out={}
    for get,mode in [(exact,'literal'),(cell,'independentCells')]:
        kc=list(map(get,K));cc=list(map(get,C));tc=get(T[end]);oc=get(T[1-end]);upper=list(map(get,U))
        for j in range(0,200):
            cut=t0+sign*width*Q(1,2**j)
            if sign==1:
                admitted=tc[1]<cut<=min(oc[0],kc[i+1][0]) and tc[0]>=kc[i][1]
                # If the cells cross their first boundary, restrict to trims
                # still inside this same literal-indexed counted piece.
                conditional=tc[1]<cut<=min(oc[0],kc[i+1][0]) and cut>=kc[i][1]
            else:
                admitted=tc[0]>cut>=max(oc[1],kc[i][1]) and tc[1]<=kc[i+1][0]
                conditional=tc[0]>cut>=max(oc[1],kc[i][1]) and cut<=kc[i+1][0]
            if not conditional:continue
            domain=(min(cut,tc[0]),max(cut,tc[1]))
            u=de_boor_box(cc,kc,p,i,domain)
            gaps=[difference(u,h) for h in upper]
            if min(x[0] for x in gaps)<=0:continue
            out[mode]=dict(relativeWidthPower=-j,
                minimumWidthBand=band(min(abs(cut-v) for v in tc)),
                gapBands={s:[band(l)[0],band(h)[1]] for s,(l,h) in zip(labels,gaps)},
                conditionalOnTrimInPiece=not admitted)
            break
    return dict(degree=p,controlCount=n,expandedSpanIndex=i,trimEnd=end,
        towardsIncreasingParameter=sign==1,availablePieceWidthBand=band(width),
        trimPointRelation=axis(A,P)['positions'],certificates=out)

want={3301:(28634,0,23881,1),20153:(1435,1,20152,0)}
scope=json.load(open(sys.argv[1])); proof=[]
for f in json.load(sys.stdin):
    r,=[x for x in scope if x['h']==f['h']]
    assert all(f[k]==r[k] for k in ("group","cfg","code","stream","expandedDigest"))
    for e in f['edges']:
        if e['edge'] not in want:continue
        fid,end,pid,pe=want.pop(e['edge'])
        g,=[x for x in r['edges'] if x['edge']==e['edge']]
        assert all(e[k]==g[k] for k in ('body','literalPrimary')) and e['literalPrimary']['value']==0
        v,w=[[x for x in e['terms'] if x['fin']==k][0] for k in (fid,pid)]
        for x in v,w:
            assert {k:y for k,y in x.items() if k not in ('surfaceInput','checkInput')} in g['terms']
        A,p,n,K,T,C,P=inputs(w)
        relation={k:z[pe] for k,z in axis(A,P)['positions'].items()}
        assert {k:z[0] for k,z in relation.items()}==dict(canonical='interior',original='above',extended='interior')
        row=prove(v,end); assert len(row['certificates'])==2
        proof.append(dict(file=f['h'],edge=e['edge'],fin=fid,host=v['host'],oppositeFIN=pid,oppositeHost=w['host'],
                          oppositeTrimEnd=pe,oppositeRelation=relation,**row))
assert not want
print(json.dumps(sorted(proof,key=lambda x:x['edge']),sort_keys=True,separators=(',',':')))
