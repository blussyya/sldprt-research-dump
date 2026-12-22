from fractions import Fraction as Q
from collections import Counter
import struct
import sys
import json

def v(r,k):return tuple(Q(x[0]) for x in struct.iter_unpack('>d',bytes.fromhex(r[k])))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def mul(a,c):return tuple(c*x for x in a)
def cross(a,b):return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))
def sq(a):return dot(a,a)
def sign(x):return (x>0)-(x<0)
def sense(x):return {'+':1,'-':-1}[x]
def ortho(n,x):return sq(n)==sq(x)==1 and dot(n,x)==0
def radial(p,a):return sub(p,mul(a,dot(p,a)/sq(a)))
def bin2(x):
    assert x>0
    k=x.numerator.bit_length()-x.denominator.bit_length()
    return k-(x<Q(2)**k)
def plane(f,u):
    G=f['carrier'];c=u['curve'];N,O=v(G,'normal'),v(G,'pvec');bad=[]
    assert sq(N)>0
    for q in (u['start'],u['end']):
        if q and (d:=dot(sub(v(q,'pvec'),O),N)):
            bad.append([q['id'],bin2(d*d/sq(N))])
    full=None
    if c['type']=='CIRCLE':
        M,K=v(c,'centre'),v(c,'normal')
        assert sq(K)>0
        if not any(cross(K,N)):
            d=dot(sub(M,O),N)
            full=dict(wholeCircleInPlane=d==0)
            if d:full['parallelPlaneGapSquaredBinMetresSquared']=bin2(d*d/sq(N))
        else:full=dict(wholeCircleInPlane=False,nonparallelNormals=True)
    return bad,full

def cyl(f,F):
    G=f['carrier']; O,A,X=[v(G,k) for k in ('pvec','axis','x_axis')]
    R,=v(G,'radius')
    assert sq(A)>0 and R>0
    out=dict(face=f['face'],surface=G['id'],literalUnitFrame=ortho(A,X),loops=[],exactOrientedBand=False)
    rims=[];gens=[]
    for L in f['records']:
        rows=[]
        for u in L['uses']:
            c=u['curve'];base=dict(edge=u['edge'],fin=u['fin'],peer=u['peer'],type=c['type'])
            rows.append(base)
            points=[v(q,'pvec') if q else None for q in (u['start'],u['end'])]
            ps=[sq(radial(sub(p,O),A))-R*R if p else None for p in points]
            num=[None if t is None else (None if not t else [sign(t),bin2(abs(t))]) for t in ps]
            base['finiteFinOffCylinderSquaredRadiusSignedBinsMetresSquared']=num
            base['bothFinVertexWordsNull']=not any(points)
            if c['type']=='CIRCLE':
                M,K,Y=[v(c,k) for k in ('centre','normal','x_axis')]
                r,=v(c,'radius')
                assert sq(K)>0 and r>0
                co=not any(cross(A,K)) and not any(radial(sub(M,O),A))
                rad=r==R
                base.update(coaxial=co,radiusEqual=rad,circleUnitFrame=ortho(K,Y))
                if not rad:base['radiusDifferenceBinMetres']=bin2(abs(r-R))
                base['finPointsOnCircle']=[None if p is None else (dot(sub(p,M),K)==0 and sq(sub(p,M))==r*r) for p in points]
                w=sign(dot(K,A))*sense(c['sense'])*sense(u['sense'])
                base['ownFinWindingRelativeToAxis']=w
                if F[u['peer']]['carrier']['type']=='PLANE':
                    base['oppositePlane']=plane(F[u['peer']],u)[1]
                p,t=[sub(q,M) if q is not None else None for q in points]
                base['antipodal']=None if p is None or t is None else not any(add(p,t))
                rims.append((dot(sub(M,O),A),p,t,w,co and rad and ortho(K,Y),base,len(L['uses'])))
            elif c['type']=='LINE':
                H,D=v(c,'pvec'),v(c,'direction');p,t=points
                assert p is not None and t is not None and sq(D)>0
                par=not any(cross(A,D))
                line=all(not any(cross(D,sub(q,H))) for q in points)
                own=dot(D,sub(t,p))*sense(c['sense'])*sense(u['sense'])>0
                base.update(generatorParallel=par,finPointsOnLine=line,finSenseAgrees=own)
                gens.append(par and line and own and all(x==0 for x in ps))
            else:
                base['unsupportedCarrier']=True
        out['loops'].append(dict(loop=L['loop'],orderedUses=rows))
    if not out['literalUnitFrame'] or len(rims)!=2:return out
    lo,hi=sorted(rims,key=lambda r:r[0])
    k=sense(f['sense'])*sense(G['sense'])
    oriented=lo[0]<hi[0] and lo[3]*k==1 and hi[3]*k==-1
    if not oriented or not all(r[4] for r in rims):return out
    if not gens and len(f['records'])==2 and all(r[6]==1 and r[5]['bothFinVertexWordsNull'] for r in rims):
        assert not (hi[3]*k==1 and lo[3]*k==-1)
        assert not (lo[3]*(-k)==1 and hi[3]*(-k)==-1)
        assert all(r[5]['oppositePlane']['wholeCircleInPlane'] for r in rims)
        out['orientedTwoFullRingBand']=True
        out['exactOrientedBand']=True
    elif len(gens)==2 and all(gens) and len(f['records'])==1 and all(all(r[5]['finPointsOnCircle']) for r in rims):
        p,t=lo[1:3];q,s=hi[1:3]
        if p!=t and p==s and t==q:
            out['exactOrientedBand']=True
            out['finiteSimpleSweep']='halfTurn' if not any(add(p,t)) else 'nonHalfTurn'
    return out

out=[]
for z in json.load(sys.stdin):
    assert z['rawRegionRoutesComplete'] and not z['priorInventory'] and not z['localsAdmitted']
    F={f['face']:f for f in z['anatomy']['fac']}
    u0=[cyl(f,F) for f in F.values() if f['carrier']['type']=='CYLINDER']
    assert all(q['exactOrientedBand'] and q['finiteSimpleSweep']=='halfTurn' for q in u0 if q['face'] in z['halfCylinderFaces'])
    pp=[]
    for f in F.values():
        if f['carrier']['type']!='PLANE':continue
        for L in f['records']:
            for u in L['uses']:
                bad,full=plane(f,u)
                if bad or full and not full['wholeCircleInPlane']:
                    pp.append(dict(face=f['face'],edge=u['edge'],fin=u['fin'],pointDistanceSquaredBinsMetresSquared=bad,circle=full))
    keep={k:z[k] for k in ('h','frame','code','config','body','faceCount','rawRegionRoutesComplete','otherCylinderFaces')}
    out.append(keep|dict(topology={k:z['anatomy'][k] for k in ('edges','vertices','loops','fins')},
        newlyChecked=[q for q in u0 if q['face'] in z['otherCylinderFaces']],planeLiteralObstructions=pp))
print(json.dumps(out,sort_keys=True,separators=(',',':')))
