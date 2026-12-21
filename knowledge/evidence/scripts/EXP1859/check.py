from fractions import Fraction as Q
from pathlib import Path
from itertools import pairwise
from math import isqrt
from struct import unpack
import sys,json,lzma

p=Path(sys.argv[3]);s=p.read_text(); exec(compile(s[:s.index('prior=json.load')],str(p),'exec'))
old={x['h']:x for x in json.load(lzma.open(sys.argv[1])) if x['h'][:8] in ('cfc0b4f6','f137df5a')}
prec={(h,w['edge']['id']):w for h,c,d,w in json.load(open(sys.argv[2]))['records']}
prior={(h,e,fin):x for h,c,d,e,fin,tr,s,x in json.load(open(sys.argv[4]))}
S=10**18
def sq(v):return sum(x*x for x in v)
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return tuple(a[(i+1)%3]*b[(i+2)%3]-a[(i+2)%3]*b[(i+1)%3] for i in range(3))
def band(q):
    assert q>=0
    a=isqrt(q.numerator*S*S//q.denominator)
    return a,a if Q(a,S)**2==q else a+1
def envelope(qq):
    a,b=qq
    return [band(a)[0],band(b)[1]]
def dist(P,A,B):
    v=sub(B,A);w=sub(P,A)
    assert sq(v)>0
    t=min(Q(1),max(Q(0),dot(v,w)/sq(v)))
    return sq(tuple(x-t*y for x,y in zip(w,v)))
def point(q):
    return [(x,x) for x in q]
def bound_result(q,t):
    lo,hi=envelope(q)
    return {'attometres':[lo,hi],'strictComparisonToLocalWord':-1 if q[1]<t*t else 1 if q[0]>t*t else 0,
            'exactZero':q[1]==0}
def number(t):
    assert t['kind']=='positive'
    return Q(unpack('>d',bytes.fromhex(t['bits']))[0])
def plane(x):
    O,N,X=[words(z) for z in x['plane']]
    Y=cross(N,X)
    xyz=[words(z) for z in x['xyz']];F=[words(z) for z in x['fin']]
    frame=[sq(N)==1,sq(X)==1,dot(N,X)==0]
    strictlyOn=[dot(sub(P,O),N)==0 for P in xyz+F]
    notes={'normalUnitReferenceUnitOrthogonal':frame,'literalPlaneMembershipOfTrimThenFIN':strictlyOn,
           'savedTrimEqualsCorrespondingFIN':[a==b for a,b in zip(xyz,F)]}
    assert sq(N)>0
    point_d2=[dot(sub(P,O),N)**2/sq(N) for P in xyz+F]
    notes.update({'literalNormalSquaredNormVsOne':sg(sq(N)-1),'literalReferenceSquaredNormVsOne':sg(sq(X)-1),
       'savedTrimFINBitEquality':[a[2]==b[2] for a,b in zip(x['xyz'],x['fin'])],
       'signedResidualOfTrimThenFIN':[sg(dot(sub(P,O),N)) for P in xyz+F],
       'signedNormalDistanceExponentBounds':[norm_bands((q,q)) for q in point_d2],
       'purePointDistanceVsEdgeWord':[bound_result((q,q),number(x['edge'])) for q in point_d2],
       'pureFINPointDistanceVsVertexWords':[bound_result((q,q),number(r)) for q,r in zip(point_d2[2:],x['vertices'])]})
    if not all(frame):return None,notes
    u={'shape':x['n'],'flags':x['flags'],'knots':x['K'],'mult':x['M'],'controls':x['C'],'params':x['p'],'senses':x['senses']}
    pq,meta=classify(u)
    p,d,n,nk=u['shape']
    if pq is None or p!=1 or not meta['continuousLiteralUV']:return None,{**notes,'refusal':'UV basis not admitted continuous degree one'}
    m=x['M']; K0=words(x['K']);k=[v for v,j in zip(K0[:nk],m[:nk]) for _ in range(j)]
    r=words(x['C']); rat=x['flags'][1]
    pts=[r[i:i+d]+(() if rat else (Q(1),)) for i in range(0,len(r),d)]
    T=[words(z)[0] for z in x['p']]
    a,b=sorted(T);Q0,Q1=pq;D=sub(Q1,Q0)
    assert sq(D)>0
    for t in sorted(set(k[p:n+1])):
        if not a<t<b:continue
        j=next(i for i in range(p,n) if k[i]<=t<k[i+1])
        w=basis(k,p,j,t);A=[sum(q*z for q,z in zip(w,v)) for v in zip(*pts)]
        P=[A[i]/A[-1] for i in (0,1)];E=sub(P,Q0)
        if E[0]*D[1]!=E[1]*D[0] or not 0<=dot(D,E)<=sq(D):
            return None,{**notes,'refusal':'nonlinear or overshooting planar UV trace'}
    P=[tuple(o+u*x+v*y for o,x,y in zip(O,X,Y)) for u,v in pq]
    notes.update({'exactAffineTrace':True,'spBasisPredictsOrder':meta['spSensePredictsOrder'],
                  'exactTrimEndpointMatch':[a==b for a,b in zip(P,xyz)],'exactFINEndpointMatch':[a==b for a,b in zip(P,F)]})
    return P,notes

out=[]
for f in json.load(sys.stdin):
    h=f['h']
    for e,b,_,trims in f['edges']:
        packs=[]
        for t in trims:
            x=t.pop()
            if x:packs.append((t,x))
        if not packs:continue
        assert len(packs)==2
        packs.sort(key=lambda row:row[0][6])
        (ct,cd),(pt,pd)=packs
        assert ct[6]=='CYLINDER' and pt[6]=='PLANE'
        assert ct[0]==pt[1] and ct[1]==pt[0] and cd['vertices']==pd['vertices'][::-1]
        assert cd['finSenses']==pd['finSenses'][::-1] and cd['finSenses'][0]!=cd['finSenses'][1]
        x,y=cd['value'],pd['value']
        z=prec[h,e]
        expected={v['fin']:v['precision'] for v in z['vertices']}
        for t,d in [(ct,x),(pt,y)]:
            assert d['edge']==z['edge'] and d['vertices']==[expected[t[1]],expected[t[0]]]
        record={'h':h,'code':f['code'],'frameDigest':f['expandedDigest'],'edge':e,'cylinderFIN':ct[0],'planeFIN':pt[0],
                'orderedCylinderVertices':cd['vertices'],'edgeToleranceWord':x['edge']['bits'],'vertexWords':[v['bits'] for v in x['vertices']]}
        B,info=plane(y)
        record['plane']=info
        UV,meta=classify(x['uv'])
        assert meta['finiteCut']=='axial line segment' and meta['constantUV']==[True,False]
        assert prior[h,e,ct[0]]['finiteCut']=='axial line segment'
        O,A,X,R=map(words,x['host']);R,=R;Y=cross(A,X)
        assert sq(A)==sq(X)==1 and dot(A,X)==0
        C=[point_boxes(u,v,O,A,X,Y,R) for u,v in UV]
        E=number(x['edge'])
        record['cylindricalTrimVsSavedPoints']=[bound_result(box_dist2(a,b),E) for a,b in zip(C,map(words,x['xyz']))]
        record['cylindricalTrimVsOrderedFIN']=[bound_result(box_dist2(a,b),number(v)) for a,b,v in zip(C,map(words,x['fin']),x['vertices'])]
        assert prior[h,e,ct[0]]['savedTrimDistanceBands']==[norm_bands(box_dist2(a,b)) for a,b in zip(C,map(words,x['xyz']))]
        assert prior[h,e,ct[0]]['orderedFINDistanceBands']==[norm_bands(box_dist2(a,b)) for a,b in zip(C,map(words,x['fin']))]
        if B is None:out.append(record);continue
        approx=[tuple((a+b)/2 for a,b in q) for q in C]
        eps=max(band(box_dist2(w,v)[1])[1] for w,v in zip(C,approx))
        H2=max(*(dist(a,*B) for a in approx),*(dist(p,*approx) for p in B))
        ha,hb=band(H2)
        HD=[max(0,ha-eps),hb+eps]
        E=number(x['edge'])
        record['symmetricHausdorffBracketAttometres']=HD
        record['hausdorffBelowSavedEdgeWord']=Q(HD[1],S)<E
        record['hausdorffAboveSavedEdgeWord']=Q(HD[0],S)>E
        choice=[box_dist2(q,p) for q,p in zip(C,reversed(B))]
        pos=max(a for a,b in choice),max(b for a,b in choice)
        record['orderedAffinePairing']=bound_result(pos,E)
        alt=[box_dist2(q,p) for q,p in zip(C,B)]
        record['unreversedAffinePairing']=bound_result((max(a for a,b in alt),max(b for a,b in alt)),E)
        record['cylindricalTrimVsSavedPoints']=[bound_result(box_dist2(a,b),E) for a,b in zip(C,map(words,x['xyz']))]
        record['cylindricalTrimVsOrderedFIN']=[bound_result(box_dist2(a,b),number(v)) for a,b,v in zip(C,map(words,x['fin']),x['vertices'])]
        record['planarTrimVsOrderedFIN']=[bound_result((sq(sub(a,b)),)*2,number(v)) for a,b,v in zip(B,map(words,y['fin']),y['vertices'])]
        record['symbolicCylinderProxyOnlyUncertaintyAttometres']=eps
        out.append(record)
    assert f==old.pop(h)
assert len(out)==4 and not old
print(json.dumps(out,separators=(',',':')))
