from fractions import Fraction as F
from pathlib import Path
from collections import Counter
import json,lzma,math,struct,sys

S=Path(sys.argv[1])
T={a['h']:a for a in json.load(lzma.open(S/'EXP2412/proof.json.xz'))}
exclude={(r['h'],r['edge']):r['frame'] for r in json.loads((S/'EXP2436/proof.json').read_bytes())['rows']}
assert len(exclude)==10
verified={(v['file'],v['edge']):v for v in json.loads((S/'EXP1824/result.json').read_bytes())['results']}
assert len(verified)==2
covered=set()
old=json.loads((S/'EXP2444/proof.json').read_bytes())['cohort']
C={k:Counter()for k in ('original','net')}
R=[];removed=set();files=set()
def val(f):
    raw=bytes.fromhex(f[2])
    result=[]
    for p in range(0,len(raw),8):
        w=raw[p:p+8]; q,=struct.unpack('>d',w)
        if not math.isfinite(q) or w.hex()=='c2bc928f996e0000':raise ValueError
        result.append(F(q))
    return result
def add(a,b):return [p+q for p,q in zip(a,b)]
def sub(a,b):return [p-q for p,q in zip(a,b)]
def mul(a,u):return [p*u for p in a]
def dot(a,b):return sum(p*q for p,q in zip(a,b))
def sq(a):return dot(a,a)
def cross(a,b):return [a[j]*b[k]-a[k]*b[j] for j,k in ((1,2),(2,0),(0,1))]
def sign(a):return (a>0)-(a<0)
def distance(p,a,b):
    d=sub(b,a); q=sq(d)
    assert q>0
    return sq(sub(p,add(a,mul(d,min(F(1),max(F(0),dot(sub(p,a),d)/q))))))
def comp(q,w,scale=18):
    n=10**scale
    j=math.isqrt(q.numerator*n*n//q.denominator)
    status='omitted' if w is None else 'literalNull' if w[2]=='c2bc928f996e0000' else 'stored'
    v=None if status!='stored' else val(w)[0]
    return [j,j if F(j,n)**2==q else j+1, status if v is None else 'positive' if v>0 else 'nonpositive',
            sign(q-v*v) if v is not None and v>0 else None]
def span(u):
    if not u or u.get('refused'):return 'incompleteArrayRoles',None
    if u['flags']!=[False,False] or u['n0'][:2]!=[1,2]:return 'notDegreeOneNonperiodicNonrationalUV',None
    deg,dim,n,nk=u['n0']
    try:
        K,M,P=val(u['K']),u['M'],val(u['Cp'])
        if len(K)!=len(M) or nk>len(K) or any(K[nk:]) or any(M[nk:]) or len(P)!=2*n or n<2:return 'incompleteKnotOrControlArray',None
        if any(m not in (1,2) for m in M[:nk]) or any(a>=b for a,b in zip(K[:nk],K[1:nk])):return 'knotOrderOrMultiplicity',None
        k=[x for x,m in zip(K[:nk],M[:nk])for _ in range(m)]
        if len(k)!=n+2 or k[0]!=k[1] or k[-2]!=k[-1]:return 'nonclampedKnots',None
        t=[val(q)[0]for q in u['limits']];lo,hi=sorted(t)
        good=[j for j in range(1,n) if k[j]<=lo<hi<=k[j+1]]
        if len(good)!=1:return 'noSingleOccupiedSpan',None
        j=good[0]
        O,N,X=map(val,u['rawPlane']);Y=cross(N,X)
        if not sq(Y):return 'degenerateRawPlaneChart',None
        out=[]
        for v in t:
            s=(v-k[j])/(k[j+1]-k[j])
            x,y=add(mul(P[2*j-2:2*j],1-s),mul(P[2*j:2*j+2],s))
            out.append(add(O,add(mul(X,x),mul(Y,y))))
        if out[0]==out[1]:return 'coincidentChartEndpoints',None
        return None,(out,not any(dot(sub(p,O),N)for p in out))
    except (ValueError,TypeError):return 'missingOrNonfiniteLiteral',None

for q in json.load(sys.stdin):
    v=T.pop(q['h'])
    assert all(q[k]==v[k] for k in ('group','code','cfg','stream','expandedDigest','primaryFaceCount','rawFaceCount'))
    C0=C[q['group']];C0.update(q['cnt']);C0['frames']+=1
    if q['cnt'].get('null'):files.add(q['h'])
    for r in q['pairs']:
        key=q['h'],r['edge']
        if key in exclude:
            assert exclude[key]==q['expandedDigest']
            removed.add(key);C0['priorExcluded']+=1;continue
        ans=[span(u)for u in r['uses']]
        R0=dict(h=q['h'],i=q['stream'],cfg=q['cfg'],c=q['code'],frame=q['expandedDigest'],edge=r['edge'],
                states=[a for a,_ in ans])
        if any(a for a,_ in ans):
            C0['pairWithheld']+=1;C0.update(a for a,_ in ans if a);R.append(R0);continue
        (X,o),(Y,p)=[b for _,b in ans]
        C0['eligible']+=1
        C0['ownPlaneTrace']+=o+p
        V=r['uses']
        vals=[max(distance(t,*B) for t in A) for A,B in ((X,Y),(Y,X))]
        pairs=[max(sq(sub(t,u)) for t,u in zip(X,P)) for P in (Y,Y[::-1])]
        assert max(vals)<=min(pairs)
        control=verified.get(key)
        if control:
            covered.add(key)
            assert r['edgeWord'][2]==control['storedEdgeTolerance']
            assert comp(max(vals),r['edgeWord'],24)[:2]==control['bidirectionalHausdorff24']
            assert comp(pairs[1],r['edgeWord'],24)[:2]==control['oppositeOrderPairedUpper24']
            C0['prior1824Reproduced']+=1
            expected={(j,v):(t,w,ok) for j,v,t,w,ok in control['vertices']}
            for j,(u,W) in enumerate(zip(V,(X,Y))):
                for peer,pnt in zip((V[1-j],u),W,strict=True):
                    t,w,ok=expected[u['fin'],peer['vertex']]
                    assert peer['word'][2]==w and ok
                    d=comp(sq(sub(val(peer['point']),pnt)),peer['word'],24)
                    assert d[:2]==t and d[-1]==-1
        else:
            C0['newEligible']+=1
        R0.update(prior1824=bool(control),own=[o,p],edgeVsHausdorff=comp(max(vals),r['edgeWord']),
                  edgeVsDirected=[comp(x,r['edgeWord'])for x in vals],
                  edgeVsSameOrReverse=[comp(x,r['edgeWord'])for x in pairs],
                  uses=[])
        for j,(u,W) in enumerate(zip(V,(X,Y))):
            p0=val(u['point']) if u['point'] else None
            stored=list(map(val,u['XYZ'])) if all(u['XYZ']) else None
            R0['uses'].append(dict(fin=u['fin'],finSense=u['finSense'],face=u['face'],plane=u['host'],vertex=u['vertex'],
                 ownVertexSameOrReversed=[comp(sq(sub(p0,t)),u['word'])for t in W] if p0 else None,
                 ownVertexToSegment=comp(distance(p0,*W),u['word']) if p0 else None,
                 storedXYZ=[comp(sq(sub(p,t)),None)for p,t in zip(stored,W)] if stored else None))
        R.append(R0)
assert not T and len(files)==26 and set(exclude)==removed and set(verified)==covered
assert sum(x['null']for x in C.values())==993
print(json.dumps(dict(counts=C,rows=R),sort_keys=True,separators=(',',':')))
