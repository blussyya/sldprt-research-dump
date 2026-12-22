import json
import sys
import math
from pathlib import Path
S=Path(sys.argv[1]);c=json.loads(Path(sys.argv[2]).read_bytes())
p=S/'EXP2192/check.py';raw=p.read_text()
exec(compile(raw[:raw.index('exec(compile(Path(__file__)')],str(p),'exec'),globals())
def cell(x):
    v=Q(x)
    if x==0:return -Q(1,2**1075),Q(1,2**1075)
    return tuple((v+Q(math.nextafter(x,d)))/2 for d in (-math.inf,math.inf))
def cells(r):return [cell(struct.unpack('>d',w)[0]) for w in bits(r)]
def cell_op(a,b,kind):
    vals=[k*v if kind=='mul' else k-v for k in a for v in b]
    return min(vals),max(vals)
def plane_cell(P,A):
    D=[cell_op(a,b,'sub') for a,b in zip(cells(P),cells(A[0]))]
    R=[cell_op(a,b,'mul') for a,b in zip(D,cells(A[1]))]
    l,h=[sum(v[i] for v in R) for i in range(2)]
    return l>0 or h<0
def ppoint(u,O,X,Y):
    return tuple(o+u[0]*x+u[1]*y for o,x,y in zip(O,X,Y))
def detail(f,G):
    N,O,X=F(G['frame'][1]),F(G['frame'][0]),F(G['frame'][2]);Y=cross(N,X)
    a=[F(z['raw']) for z in f['points']]
    rr={k:f[k] for k in ('edge','fin','peer','primary','ownTrim','oppositeUnlooped','oppositeCurve','finSense')}
    rr.update(points=[x['id'] for x in f['points']],vertices=[x['vertex'] for x in f['points']],
        actualPointsOnOwnPlane=[inner(diff(z,O),N)==0 for z in a],
        strictPlaneCellExclusions=[plane_cell(z['raw'],G['frame']) for z in f['points']])
    assert not any(x and y for x,y in zip(rr['actualPointsOnOwnPlane'],rr['strictPlaneCellExclusions']))
    if 'line' in f:
        p,d=map(F,f['line']);assert inner(d,d)>0
        rr['actualPointsOnLine']=[not any(cross(diff(z,p),d)) for z in a]
        rr['literalLineOnPlane']=inner(diff(p,O),N)==inner(d,N)==0
        rr['strictLineCellExclusions']=[]
        rr['pointToLiteralLineDistanceMetreBins']=[]
        for y,v in zip(a,f['points']):
            D=[cell_op(m,n,'sub') for m,n in zip(cells(v['raw']),cells(f['line'][0]))]
            W=cells(f['line'][1])
            R=[cell_op(cell_op(D[i-2],W[i-1],'mul'),cell_op(D[i-1],W[i-2],'mul'),'sub') for i in range(3)]
            rr['strictLineCellExclusions'].append(any(l>0 or h<0 for l,h in R))
            z=cross(diff(y,p),d);D2=inner(z,z)/inner(d,d)
            rr['pointToLiteralLineDistanceMetreBins'].append(floorbin(D2) if D2 else None)
    if 'spline' not in f:return rr
    q=f['spline']
    rr['pcurve']={k:q[k] for k in ('d','n','dim','periodic','rational','trimSense','spSense','basisSense')}
    if q['periodic'] or q['rational'] or q['d']!=2:
        rr['status']='not literal nonperiodic quadratic polynomial';return rr
    ss=q|dict(controls=q['c'])
    if len(bits(q['knots']))!=q['nKnots'] or len(q['mult'])!=q['nKnots']:
        rr['status']='native counted knot layout withheld';return rr
    L,U=curve(ss)
    p=[F(r)[0] for r in q['params']]
    if not all(t is not None for t in p) or not L[3][0]<=min(p)<max(p)<=L[3][1]:
        rr['status']='finite canonical parameter guard';return rr
    rr['params']=[str(t) for t in p]
    rr['occupiedSpans']=sum(min(b,max(p))>max(a,min(p)) for a,b in zip(L[2],L[2][1:]))
    rr['exactUnitOrthoPlane']=inner(N,N)==inner(X,X)==1 and inner(N,X)==0
    UV=[U(t) for t in p]
    out=[ppoint(z,O,X,Y) for z in UV]
    T=list(map(F,q['xyz']))
    rr.update(status='raw finite endpoints evaluated',rawSavedOrder=[x==y for x,y in zip(out,T)],
         rawMatchesFin=[x==y for x,y in zip(out,a)],rawMatchesReverseFin=[x==y for x,y in zip(out,a[::-1])],
         rawPointToFinDistanceMetreBins=[floorbin(d2(x,z)) if x!=z else None for x,z in zip(out,a)])
    if not rr['exactUnitOrthoPlane']:
        if inner(N,X)==0:
            V=[normalized_gap(*uv,O,X,Y,z) for uv,z in zip(UV,a)]
            rr['normalizedPlaneStrictFinMisses']=[z[0]>0 for z in V]
    return rr
from math import comb

def product(A,B,op):
    p,q=len(A)-1,len(B)-1
    return [sum(Q(comb(p,i)*comb(q,k-i),comb(p+q,k))*op(A[i],B[k-i])
               for i in range(max(0,k-q),min(p,k)+1)) for k in range(p+q+1)]

def cross2(a,b):return a[0]*b[1]-a[1]*b[0]

def polynomial_pieces(u):
    s=u['spline']
    assert u['finSense']==s['trimSense']==s['spSense']==s['basisSense']=='+'
    L,E=curve(s)
    d,n,K,_,_=L; a,b=[F(t)[0] for t in s['params']]
    assert d==2 and a<b and L[3][0]<=a<b<=L[3][1]
    B=sorted({a,b,*[x for x in K if a<x<b]})
    assert all(K.count(x)<=d for x in B if K[d]<x<K[n])
    out=[]
    for p,q in zip(B,B[1:]):
        A,M,C=[E(t) for t in (p,(p+q)/2,q)]
        B0=tuple(2*m-(a+b)/2 for m,a,b in zip(M,A,C))
        for x in (Q(1,4),Q(3,4)):
            X=tuple((1-x)**2*a+2*x*(1-x)*b+x*x*c for a,b,c in zip(A,B0,C))
            assert X==E(p+x*(q-p))
        out.append((A,B0,C))
    return out

def nest(G,rows):
    if any(f['primary'] is not None or not f['oppositeUnlooped'] or f['oppositeCurve'] is not None or
           not all(f.get('rawMatchesFin',[])) or not all(f.get('rawSavedOrder',[])) or not f.get('exactUnitOrthoPlane')
           for l in rows for f in l['fins']):
        return dict(status='literal carrier endpoint or unit-plane guard refused')
    assert G['fullEdgeRoster'] and G['fullVertexRoster'] and G['completeFaceAndLoopRoster']
    assert all(len(fi['fins'])==2 for fi in G['loops'])
    assert all(all(f['actualPointsOnOwnPlane']) for l in rows for f in l['fins'])
    C=[[p for f in l['fins'] for p in polynomial_pieces(f)] for l in G['loops']]
    if any(not all(z[-1]==v[0] for z,v in zip(E,E[1:]+E[:1])) for E in C):
        return dict(status='exact UV joins refused')
    mid=tuple((min(v[i] for E in C for p in E for v in p)+max(v[i] for E in C for p in E for v in p))/2 for i in range(2))
    groups=[];rads=[]
    for E in C:
        pieces=[tuple(diff(v,mid) for v in p) for p in E]
        pts=[p[0] for p in pieces];d0=[];rad=[]
        for p in pieces:
            d=[tuple(2*w for w in diff(p[i+1],p[i])) for i in range(2)]
            ds=product(p,d,cross2)
            if not all(cmp(x)==cmp(ds[0])!=0 for x in ds) or not all(inner(v,p[0])>0 for v in p):
                return dict(status='strict angular/half-plane hull guard refused')
            d0.append(cmp(ds[0]));rad.extend(product(p,p,inner))
        if len(set(d0))!=1 or min(rad)<=0:
            return dict(status='consistent angular sign or positive radius refused')
        ray=next((r for r in [(Q(1),Q(i)) for i in (0,1,-1,2,-2,3,-3)] if all(cross2(r,k) for k in pts)),None)
        if ray is None:return dict(status='all rays by a native knot')
        a=d0[0]
        cnt=sum(cmp(cross2(ray,p))==-a and cmp(cross2(ray,q))==a for p,q in zip(pts,pts[1:]+pts[:1]))
        groups.append(dict(pieces=len(E),orientation=a,rayCrossings=cnt))
        rads.append((min(rad),max(rad)))
    outer=0 if rads[0][0]>rads[1][1] else 1 if rads[1][0]>rads[0][1] else None
    if outer is None:return dict(status='whole-loop radial separation refused',loops=groups)
    sf=1 if G['faceSense']==G['planeSense'] else -1
    lo=sqrt_iv(rads[outer][0]);hi=sqrt_iv(rads[1-outer][1])
    assert lo[0]>hi[1]
    B=[((lo[0]-hi[1])*10**12).__floor__(),((lo[1]-hi[0])*10**12).__ceil__()]
    ok=groups[outer]['orientation']==sf and groups[1-outer]['orientation']==-sf and all(r['rayCrossings']==1 for r in groups)
    return dict(status='complete exact oriented nested plane loops' if ok else 'whole-loop winding guard refused',
                loops=groups,outerLoopOrdinal=outer,radialGapPicometreBounds=B)

r,=json.load(sys.stdin)['rows']
assert r['h']==c['h'] and r['localDigest']==c['ordinaryLocalBodiesStreamDigest']
assert all(not x['scope']['bodies'] for x in r['sources']) and r['cfg']==0
assert r['sel']=='header' and all(t['guarded'] and all(not x['scope']['bodies'] for x in t['steps']) for t in r['states'])
inv=json.loads((S/'EXP2082/inventory.json').read_bytes())['sheets']
alias=json.loads(Path(sys.argv[3]).read_bytes())
priorNested=json.loads((Path(sys.argv[2]).parent/'prior-e2313.json').read_bytes())
assert len(priorNested)==2
old={x['frameOrdinal']:x for x in c['archive']}
out=[]
for i,q in enumerate(r['local']):
    z=q['trimProbe']
    if not z:continue
    j=old.pop(i);assert q['digest']==j['frame'] and j['member']==1 and j['ownerComplete']
    B,=q['scope']['bodies']
    assert B['member']==1 and B['id']==z['body'] and B['atom']==j['archiveAtom']
    D={k:z[k] for k in ('body','face','plane','faceSense','planeSense','fullEdgeRoster','fullVertexRoster','completeFaceAndLoopRoster')}
    D.update(frame=q['digest'],atom=B['atom'],ordinal=i,loops=[dict(loop=l['loop'],fins=[detail(f,z) for f in l['fins']]) for l in z['loops']])
    D["wholePlaneLoops"]=nest(z,D["loops"])
    x,=[y for y in alias if y['h']==r['h'] and y['config']==r['cfg'] and y['atom']==B['atom']
         and y['rawSectionFaceId']==z['faceId']]
    assert x['member']==1 and x['hasFACEIDAlias']
    D['nativeAlias']=x
    if D['wholePlaneLoops']['status']=='complete exact oriented nested plane loops':
        assert not any(e['fileSHA256']==r['h'] and e['config']==r['cfg'] and
                       e['nativeBody']['index']==x['body'] for e in inv)
        assert q['digest'] not in {e.get('expandedSourceSHA256') for e in inv}
        assert all(e['frame']!=q['digest'] and (e['h'],e['identity']['nativeAlias']['body'])!=(r['h'],x['body'])
                   for e in priorNested)
    out.append(D)
assert not old and len(out)==4
print(json.dumps(out,sort_keys=True,separators=(',',':')))
