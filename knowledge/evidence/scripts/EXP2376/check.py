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

def circle_test(c,s,faceWord,edgeWord,bodyWord):
    C=vec(c,'centre');N=vec(c,'normal');X=vec(c,'x_axis');R,=vec(c,'radius')
    assert sq(N)>0 and sq(X)>0 and not dot(N,X) and R>0
    frameExact=sq(N)==sq(X)==1
    A0=sq(X);B0=sq(cross(N,X))
    def different(q):return (q>0)-(q<0)
    def total(a,b):
        return dict(rawAffineCardinalsResidualSigns=[different(a),different(b)],
                    literalCircleOrthonormal=frameExact,rawAffineCannotContainOpenArc=bool(a or b))

    if s['type']=='PLANE':
        A=vec(s,'normal');O=vec(s,'pvec');assert sq(A)>0
        signed=dot(dis(C,O),A)
        h=sq(cross(N,A));delta=signed*signed/sq(A) if not h and signed else None
        return dict(model='geometric circle in saved normal plane',
                    status='whole carrier' if not h and not signed else 'parallel disjoint' if not h else 'no open arc',
                    literalCircleOrthonormal=frameExact,
                    squaredOffsetMetre2Bin=bin2(delta) if delta is not None else None,
                    distanceVsOwnFaceWord=cmp(delta,faceWord) if delta is not None else None,
                    distanceVsOwnEdgeWord=cmp(delta,edgeWord) if delta is not None else None,
                    distanceVsSeparateBodyLinear=cmp(delta,bodyWord) if delta is not None else None)
    A=vec(s,'axis');O=vec(s,'centre' if s['type']=='TORUS' else 'pvec');assert sq(A)>0
    d=dis(C,O);a=dot(d,A);D=sq(cross(d,A))/sq(A)
    if D or any(cross(N,A)):return dict(status='coaxial guard withheld')
    if s['type']=='CYLINDER':
        R0,=vec(s,'radius');assert R0>0
        g=R-R0
        return dict(model='geometric cylinder axis line; geometric circle',status='constant radial mismatch' if g else 'whole carrier',
                    signedRadialDifference=different(g),radialGapMetreBin=bin2(abs(g)) if g else None,
                    **total(R*R*A0-R0*R0,R*R*B0-R0*R0))
    if sq(A)!=1:return dict(status='literal unit axis guard withheld')
    if s['type']=='CONE':
        R0,=vec(s,'radius');sin,=vec(s,'sin_half_angle');cos,=vec(s,'cos_half_angle')
        if cos<=0:return dict(status='positive cosine guard withheld')
        target=R0+a*sin/cos
        if target<=0:return dict(status='positive nappe guard withheld')
        g=R-target
        return dict(model='signed literal cone slope and exact unit axis',status='constant radial mismatch' if g else 'whole carrier',
                    signedRadialDifference=different(g),radialGapMetreBin=bin2(abs(g)) if g else None,
                    oppositeSlopePositive=R0-a*sin/cos>0,
                    oppositeSlopeExact=(R0-a*sin/cos)==R,
                    **total(R*R*A0-target*target,R*R*B0-target*target))
    if s['type']=='TORUS':
        M,=vec(s,'major_radius');m,=vec(s,'minor_radius')
        if not M>m>0:return dict(status='ring torus guard withheld')
        g=(R-M)**2+a*a-m*m
        inv=lambda d:(d+a*a+M*M-m*m)**2-4*M*M*d
        pp=inv(R*R)
        assert pp==g*((R+M)**2+a*a-m*m)
        return dict(model='ring torus meridian on exact unit axis',status='constant meridian mismatch' if g else 'whole carrier',
                    signedMeridianSquaredDifference=different(g),meridianSquaredGapMetre2Bin=bin2(abs(g)) if g else None,
                    meridianQuarticSign=different(pp),**total(inv(R*R*A0),inv(R*R*B0)))
    return dict(status='support law withheld')

def run(G):
    def group(t):return {i for i,n in G.items() if n['type']==t}
    def walk(i,t,nxt,prv=None):
        out=[]
        while i:
            x=G[i];assert x['type']==t and i not in out
            if prv:assert x['p'][prv]==(out[-1] if out else 0)
            out.append(i);i=x['p'][nxt]
        return out
    b,=group('BODY');B=G[b];assert B['bodyType']==1
    region=walk(B['p']['region'],'REGION','next','previous')
    assert set(region)==group('REGION') and sorted(G[i]['c']['type'] for i in region)==['S','V']
    shell=set();F={}
    for i in region:
        n=G[i];assert n['p']['body']==b
        for j in walk(n['p']['shell'],'SHELL','next'):
            a=G[j];assert j not in shell and a['p']['region']==i and a['p']['body'] in (0,b)
            shell.add(j)
            for h,nn,pr,role in [('face','next','previous','shell'),('front_face','next_front','previous_front','front_shell')]:
                roster=walk(a['p'][h],'FACE',nn,pr)
                assert all(G[f]['p'][role]==j for f in roster)
                if roster:
                    assert role not in F;F[role]=(i,j,roster)
    assert shell==group('SHELL') and len(shell)==2
    assert set(F['shell'][2])==set(F['front_shell'][2])==group('FACE')
    assert F['shell'][:2]!=F['front_shell'][:2] and B['p']['shell']==F['shell'][1]
    E=walk(B['p']['edge'],'EDGE','next','previous')
    assert set(E)==group('EDGE') and all(G[e]['p']['owner']==b for e in E)
    assert B['p']['vertex']==0 and not group('VERTEX') and not group('POINT')
    sides={e:[] for e in E}
    def valid_surface(f,a):
        j=a['p']['owner'];seen=set()
        while j and j not in seen:
            q=G[j];assert q['type']=='FACE' and q['p']['surface']==a['id']
            seen.add(j);j=q['p']['next_on_surface']
        assert (not j or j==a['p']['owner']) and f in seen
    for f in sorted(group('FACE')):
        F0=G[f];a=G[F0['p']['surface']];valid_surface(f,a)
        L=walk(F0['p']['loop'],'LOOP','next')
        assert L
        for l0 in L:
            l=G[l0];assert l['p']['face']==f
            k=l['p']['fin'];fin=G[k];p=fin['p']
            assert fin['type']=='FIN' and p['forward']==p['backward']==k and p['loop']==l0
            assert p['vertex']==p['next_at_vx']==0
            o=G[p['other']]
            assert o['type']=='FIN' and o['p']['other']==k and o['p']['edge']==p['edge']
            assert {fin['c']['sense'],o['c']['sense']}=={'+','-'}
            e=p['edge']; assert G[e]['p']['fin']==(k if fin['c']['sense']=='+' else o['id'])
            sides[e].append((f,l0,k,a['id']))
    assert {v[2] for ss in sides.values() for v in ss}==group('FIN')
    assert {v[1] for ss in sides.values() for v in ss}==group('LOOP') and all(len(z)==2 for z in sides.values())
    out=[]
    for e in E:
        w=G[e];c=G.get(w['p']['curve'])
        t=dict(edge=e,primary=c['type'] if c else None,carrier=c['id'] if c else None,sides=[],edgePrecision=word(w,'tolerance'))
        if c:
            assert c['p']['owner']==e
            if c['type']=='TRIMMED_CURVE':
                cb=G[c['p']['basis_curve']]
                t.update(basis=cb['type'],trimPointIncidenceWithheld=True)
        for f,j,k,a in sides[e]:
            A=G[a];fin=G[k];ownedTrim=G.get(fin['p']['curve'])
            u=dict(face=f,savedFace=G[f]['savedId'],loop=j,fin=k,finSense=fin['c']['sense'],circleSense=c['c']['sense'] if c else None,faceSense=G[f]['c']['sense'],surfaceSense=A['c']['sense'],support=a,supportType=A['type'],facePrecision=word(G[f],'tolerance'),
                   ownTrim=ownedTrim['type'] if ownedTrim else None,ownTrimId=ownedTrim['id'] if ownedTrim else None)
            if ownedTrim:
                assert ownedTrim['p']['owner']==k and ownedTrim['type']=='TRIMMED_CURVE'
                bc=G[ownedTrim['p']['basis_curve']]
                assert bc['type']=='SP_CURVE' and bc['p']['surface']==a
                u['ownTrimBasis']=bc['type']
            if c and c['type']=='CIRCLE':
                u.update(circle_test(c,A,u['facePrecision'],t['edgePrecision'],word(B,'res_linear')))
            t['sides'].append(u)
        out.append(t)
    return dict(topology=dict(regions=region,shells=sorted(shell),faces=sorted(group('FACE')),vertices=[]),
                edges=out,bodyLinearSeparate=word(B,'res_linear'),bodySize=word(B,'res_size'))

S=Path(sys.argv[1])
p0=json.load(__import__('lzma').open(S/'EXP1605/proof.json.xz'))
inv=json.loads((S/'EXP2082/inventory.json').read_bytes())['solids']
rr=json.load(sys.stdin);assert len(rr)==2
for z in rr:
    assert not any(a['fileSHA256']==z['h'] for a in inv)
    g=z.pop('geometry')
    prev,=[p for p in p0 if p['h']==z['h']]
    assert prev['config']==z['cfg'] and prev['code']==z['code']
    z.update(run({a['id']:a for a in g}),priorTorusGate=prev['status'],priorGateFace=prev['face'])
print(json.dumps(sorted(rr,key=lambda x:x['h']),sort_keys=True,separators=(',',':')))
