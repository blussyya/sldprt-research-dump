from collections import Counter
from fractions import Fraction as F
from hashlib import sha256
from pathlib import Path
import io
import json
import runpy
import sys
from contextlib import redirect_stdout

save=sys.stdin
sys.stdin=io.StringIO('[]')
with redirect_stdout(io.StringIO()):
    line=runpy.run_path(sys.argv[2])
sys.stdin=save
vv,distance_bin,d2,sgn=map(line.get,('vv','distance_bin','d2','sign'))
source=Path(sys.argv[1])/'EXP1552'/'check.py'
bx={}
exec(compile(source.read_text().split('P=json.load(sys.stdin)')[0],str(source),'exec'),bx)
bezier,de_boor,project=map(bx.get,('bezier','de_boor','project'))


def digest(x):
    return sha256(json.dumps(x,separators=(',',':')).encode()).hexdigest()


def rational_digest(x):
    return digest([[[[q.numerator,q.denominator] for q in p] for p in spline] for spline in x])


seen=Counter()
def examine(r):
    old={k:v for k,v in r.items() if k not in ['slots','endpoints','mult','legacy']}
    if r['status']!='bound':
        return old
    b=r['shape']
    old['fieldOffsets']={k:[v['start'],v['end']] if v else None for k,v in r['slots'].items()}
    old['edgePoints']=[{k:q[k] for k in ('v','p')}|{'offsets':[q['xyz']['start'],q['xyz']['end']]} for q in r['endpoints']]
    old['priorInputDigest']=digest(r['legacy'])
    if b['periodic']:
        return {**old,'status':'periodic native basis unassigned'}
    d,n,j=b['degree'],b['controlCount'],b['dim']
    if not (isinstance(d,int) and 1<=d<=8 and isinstance(n,int) and n>d and j==4):
        return {**old,'status':'unsupported homogeneous degree or dimension'}
    S={k:vv(p) for k,p in r['slots'].items()}
    q,m=S['knots'],r['mult']
    if q is None or len(q)!=len(m) or sorted(set(q))!=list(q) or any(not 1<=u<=d+1 for u in m):
        return {**old,'status':'invalid raw knot words or multiplicity'}
    K=[p for p,m0 in zip(q,m) for _ in range(m0)]
    H=S['controls']
    if H is None or len(K)!=n+d+1 or len(H)!=n*j:
        return {**old,'status':'invalid homogeneous control length'}
    C=[list(H[i:i+j]) for i in range(0,len(H),j)]
    if any(p[3]<=0 for p in C):
        return {**old,'status':'nonpositive raw weights'}
    if S['param1'] is None or S['param2'] is None:
        return {**old,'status':'omitted or null trim params'}
    t,u=S['param1'][0],S['param2'][0]
    if not K[d]<=min(t,u)<max(t,u)<=K[n]:
        return {**old,'status':'empty or outside literal knot domain'}
    if any(r[k] not in ('+','-') for k in ('trimSense','curveSense')):
        return {**old,'status':'unknown stored sense'}
    signs=sgn(u-t)==(1 if r['trimSense']==r['curveSense'] else -1)
    used=[]
    segments=[]
    for i in range(d,n):
        a,z=max(K[i],min(t,u)),min(K[i+1],max(t,u))
        if not a<z:
            continue
        B=bezier(a,z,i,d,K,C)
        if any(p[3]<=0 for p in B):
            return {**old,'status':'nonpositive cropped Bernstein weight'}
        assert len(B)==d+1
        if segments and project(segments[-1][-1])!=project(B[0]):
            return {**old,'status':'discontinuity at occupied knot join'}
        assert project(B[0])==project(de_boor(a,i,d,K,C))
        assert project(B[-1])==project(de_boor(z,i,d,K,C))
        segments.append(B)
        used.append([i,a!=K[i],z!=K[i+1]])
    assert segments
    P=list(map(tuple,[project(segments[0][0]),project(segments[-1][-1])]))
    if t>u:
        P=P[::-1]
    V=[vv(x['xyz']) for x in r['endpoints']]
    T=[S['trim1'],S['trim2']]
    if None in V or None in T:
        return {**old,'status':'missing or null endpoint words'}
    equalT=[x==y for x,y in zip(P,T)]
    equalV=[x==y for x,y in zip(P,V)]
    distinct=P[0]!=P[1]
    opposite=[x==y for x,y in zip(P,V[::-1])]
    strict=all(equalT) and all(equalV) and signs and distinct
    if strict:
        assert not any(opposite)
    geometry=rational_digest(segments)
    if strict:
        seen[geometry]+=1
    return {**old,'status':'exact finite rational B-curve cut' if strict else 'domain represented but endpoint or sense mismatch',
            'wholeAdmittedIntervalRepresented':True,'allCroppedWeightsPositive':True,
            'spanCount':len(segments),'clippedSpanCount':sum(bool(a or z) for _,a,z in used),
            'occupiedKnotSpans':used,'nonemptyParameterInterval':True,
            'normalizedExplicitParameterOrder':sgn(u-t),'parameterOrderAgreesSenses':signs,
            'endpointPositionsDistinct':distinct,'exactTrimPointOrderMatch':equalT,'exactFINVertexOrderMatch':equalV,
            'reversedFINVertexMatch':opposite,'trimEndpointGapPow2Metres':[distance_bin(d2(x,y)) for x,y in zip(P,T)],
            'vertexEndpointGapPow2Metres':[distance_bin(d2(x,y)) for x,y in zip(P,V)],
            'exactBernsteinControlDigest':geometry}


p=json.load(sys.stdin)
frames=[];counts=Counter();meta=Counter()
for f in p:
    rows=[examine(r) for r in f['data']]
    for r in rows:
        counts[r['status']]+=1
        if r.get('wholeAdmittedIntervalRepresented'):
            meta['positiveDomains']+=1
            meta['occupiedSpans']+=r['spanCount']
            meta['clippedSpans']+=r['clippedSpanCount']
            meta['bothTrimPointsExact']+=all(r['exactTrimPointOrderMatch'])
            meta['bothActualVerticesExact']+=all(r['exactFINVertexOrderMatch'])
    frames.append({**{k:f[k] for k in ('h','code','config','stream','frame','offsets','bytes','streamDigest','expandedDigest')},'rows':rows})
P=[(f,r) for f in frames for r in f['rows'] if r['status']=='exact finite rational B-curve cut']
meta['positiveRecordCount']=len(P)
meta['positiveExactBernsteinSignatures']=len(seen)
meta['positiveDigestDistinctFrameRecords']=len({(f['expandedDigest'],r['edge']) for f,r in P})
meta['positiveDistinctFiles']=len({f['h'] for f,r in P})
print(json.dumps({'frames':frames,'counts':counts,'summary':meta},separators=(',',':'),sort_keys=True))
