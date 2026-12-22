import collections
import json
import math
import struct
import sys
from fractions import Fraction as Q
from pathlib import Path

def dis(a,b):return tuple(x-y for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return tuple(a[i-2]*b[i-1]-a[i-1]*b[i-2] for i in range(3))
def sq(a):return dot(a,a)
def qword(h):
    assert h!='c2bc928f996e0000'
    x=struct.unpack('>d',bytes.fromhex(h))[0]
    assert math.isfinite(x)
    return Q(x)
def vec(n,k):return tuple(map(qword,n['v'][k]))
def bin2(x):
    p=x.numerator.bit_length()-x.denominator.bit_length()
    if x<Q(2)**p:p-=1
    assert Q(2)**p<=x<Q(2)**(p+1)
    return (p,p+1)
def word(n,k):
    if k not in n['v']:return dict(state='omitted')
    h,=n['v'][k]
    s='literalNull' if h=='c2bc928f996e0000' else ('positive' if qword(h)>0 else 'literalZero' if not qword(h) else 'other')
    return dict(state=s,field=n['type']+'.'+k,id=n['id'],span=n['s'][k],bits=h)
def cmp(d,w):
    if w['state']!='positive':return w['state']
    v=d-qword(w['bits'])**2
    return -1 if v<0 else 1 if v>0 else 0

def node(G,n,k,t):
    q=G[n['p'][k]];assert q['type']==t
    return q

def walk(G,u,t,k,prv=None):
    found=[]
    while u:
        n=G[u];assert n['type']==t and u not in found
        if prv:assert n['p'][prv]==(found[-1] if found else 0)
        found.append(u);u=n['p'][k]
    return found

def square_root_width(x):
    d=2**180
    i=math.isqrt((x*d*d).__floor__())
    return Q(i,d),Q(i+1,d)

def absolute_sqrt_gap(x,y):
    lo,hi=square_root_width(x)
    a,b=(lo-y,hi-y) if x>y*y else (y-hi,y-lo)
    assert 0<a<=b
    return [bin2(a)[0],bin2(b)[1]]

def witness(G,e,f,S,C,N,X,M,m,points):
    typ=S['type'];c0=e['id']
    assert typ in ('PLANE','CYLINDER','CONE')
    O=vec(S,'pvec')
    A=vec(S,'normal' if typ=='PLANE' else 'axis')
    assert sq(A)>0
    d=dis(C,O)
    # Raw-affine cardinal samples use stored X and N×X without rescaling.
    U=tuple(M*x for x in X);V=tuple(m*x for x in cross(N,X))
    q=lambda t:tuple(c+((1-t*t)*u+2*t*v)/(1+t*t) for c,u,v in zip(C,U,V))
    signs=lambda w:[(a>0)-(a<0) for a in w]
    if typ=='PLANE':
        w=dot(d,A);h=sq(cross(N,A))
        off=w*w/sq(A)
        p=dot(U,A);q0=dot(V,A)
        g={'geometricEllipsePlaneCanCoincide':not w and not h,'normalParallel':not h,
           'rawAffineEntirePlaneDisjoint':w*w>p*p+q0*q0,
           'rawAffineSignedCentreAgainstPlane':(w>0)-(w<0),
           'parallelPlaneGapSquaredMetre2Bin':bin2(off) if not h and off else None}
        val=lambda P:dot(dis(P,O),A)
    elif typ=='CYLINDER':
        R,=vec(S,'radius');assert R>0
        na=dot(N,A)
        if na:
            ms=R*R*sq(A)*sq(N)/(na*na)
            d2=sq(cross(d,A))/sq(A)
            g=dict(geometricEllipsePossible=(M*M==ms and m==R and not d2),
                centerMissAxisSquaredMetre2Bin=bin2(d2) if d2 else None,
                majorSquaredDifferenceMetre2Bin=bin2(abs(M*M-ms)) if M*M!=ms else None,
                majorRadiusAbsoluteGapMetreBins=absolute_sqrt_gap(ms,M) if M*M!=ms else None,
                archiveMajorSquaredMinusRequiredSign=(M*M>ms)-(M*M<ms),
                minorRadiusDifferenceMetreBin=bin2(abs(m-R)) if m!=R else None)
        else:
            g=dict(planeParallelToCylinderAxisCannotContainNondegenerateEllipse=True)
        val=lambda P:sq(cross(dis(P,O),A))/sq(A)-R*R
    else:
        R,=vec(S,'radius');s,=vec(S,'sin_half_angle');c,=vec(S,'cos_half_angle')
        if not (R>0 and c>0 and sq(A)==1):
            return dict(supportType=typ,status='literal cone guard withheld',face=f['id'],support=S['id'])
        val=lambda P:c*c*sq(cross(dis(P,O),A))-(R*c+s*dot(dis(P,O),A))**2
        g=dict(signedConeCheck='nonzero excludes both signed nappes; zero would need branch proof')
    ss=signs([val(q(Q(t))) for t in (-2,-1,0,1,2)])
    if typ=='CYLINDER':
        omitted=val(tuple(c-u for c,u in zip(C,U)))
        g['rawAffineCylinderOmittedHalfAnglePointNonzero']=bool(omitted)
        alternating=all(x*y==-1 for x,y in zip(ss,ss[1:]))
        g['rawAffineCylinderRootCountFromDegreeAndSigns']=4 if alternating and omitted else None
    pvals=[val(p) for p in points]
    return g|dict(supportType=typ,support=S['id'],face=f['id'],rawAffineSamplesSigns=ss,
                  rawAffineCannotContainOpenArc=any(ss),actualPointSupportSigns=signs(pvals))

S=Path(sys.argv[1])
r,=json.load(sys.stdin);G={n['id']:n for n in r.pop('geometry')}
inv=json.loads((S/'EXP2082/inventory.json').read_bytes())['solids']
assert not any(x['fileSHA256']==r['h'] for x in inv)
prior=json.loads((S/'EXP2172/proof.json').read_bytes())
def nested(obj):
    if isinstance(obj,dict):
        yield obj
        for a in obj.values():yield from nested(a)
    elif isinstance(obj,list):
        for a in obj:yield from nested(a)
old,=[v for v in nested(prior) if v.get('h')==r['h'] and 'rows' in v]
assert old['frame']==r['frame'] and old['body']==r['body'] and old['config']==r['cfg']
B=G[r['body']];assert B['bodyType']==1
regions=walk(G,B['p']['region'],'REGION','next','previous')
FS=set()
for a in regions:
    reg=G[a];assert reg['p']['body']==B['id']
    for j in walk(G,reg['p']['shell'],'SHELL','next'):
        sh=G[j];assert sh['p']['region']==a
        for head,nxt,prev,key in [('face','next','previous','shell'),('front_face','next_front','previous_front','front_shell')]:
            use=walk(G,sh['p'][head],'FACE',nxt,prev)
            assert all(G[i]['p'][key]==j for i in use)
            FS.update(use)
assert sorted(G[i]['c']['type'] for i in regions)==['S','V'] and len(FS)==14
out=[]
for q in old['rows']:
    e=G[q['edge']];ell=node(G,e,'curve','ELLIPSE')
    assert e['p']['owner']==B['id'] and ell['id']==q['ellipse'] and ell['p']['owner']==e['id']
    assert q['status']=='ellipseFrameWithheld'
    C,N,X=[vec(ell,k) for k in ('centre','normal','x_axis')]
    M,=vec(ell,'major_radius');m,=vec(ell,'minor_radius')
    assert M>m>0 and sq(N)>0 and sq(X)>0 and any(cross(N,X))
    a=node(G,e,'fin','FIN');b=node(G,a,'other','FIN')
    assert a['c']['sense']=='+' and b['c']['sense']=='-' and b['p']['other']==a['id']
    points=[];vx=[]
    for fin in (a,b):
        assert fin['p']['edge']==e['id'] and not fin['p']['curve']
        v=node(G,fin,'vertex','VERTEX');P=node(G,v,'point','POINT')
        assert v['p']['owner']==B['id'] and P['p']['owner']==v['id']
        points.append(vec(P,'pvec'));vx.append([v['id'],P['id']])
    assert points[0]!=points[1]
    uses=[]
    for fin in (a,b):
        l=node(G,fin,'loop','LOOP');f=node(G,l,'face','FACE')
        assert f['id'] in FS and l['id'] in walk(G,f['p']['loop'],'LOOP','next')
        root=l['p']['fin'];j=root;seen=set()
        while j not in seen:
            z=G[j];assert z['type']=='FIN' and z['p']['loop']==l['id']
            seen.add(j);k=G[z['p']['forward']]
            assert k['p']['backward']==j
            assert G[k['p']['other']]['p']['vertex']==z['p']['vertex']
            j=k['id']
        assert j==root and fin['id'] in seen
        s=G[f['p']['surface']]
        u=witness(G,e,f,s,C,N,X,M,m,points)
        uses.append(u|dict(fin=fin['id'],loop=l['id'],faceSense=f['c']['sense'],finSense=fin['c']['sense'],ownFaceTolerance=word(f,'tolerance')))
    out.append(dict(edge=e['id'],ellipse=ell['id'],savedFrameDotSign=(dot(N,X)>0)-(dot(N,X)<0),
                    literalEllipsePlaneEndpointSigns=[(dot(dis(p,C),N)>0)-(dot(dis(p,C),N)<0) for p in points],
                    orderedVerticesAndPoints=vx,uses=uses,localEdgeTolerance=word(e,'tolerance'),
                    vertexWords=[word(G[v],'tolerance') for v,_ in vx]))
rows18000=[x for x in json.load(__import__('lzma').open(S/'EXP1448/checked.json.xz'))['rows'] if x['code']==18000]
assert len(rows18000)==16 and {x['group'] for x in rows18000}=={'original'} and not any(x['saveCode']==18000 for x in inv)
r.update(refusedRoutes=out,code18000PinnedScope=dict(original=16,net=0,exactBodiesInEXP2082=0),
         bodyLinearSeparate=word(B,'res_linear'))
print(json.dumps(r,sort_keys=True,separators=(',',':')))
