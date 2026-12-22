import collections
import json
import math
import struct
import sys
from fractions import Fraction as Q
from pathlib import Path

S=Path(sys.argv[1])
r,=json.load(sys.stdin)['rows']
prior=next(q for q in json.loads((S/'EXP2201/proof.json').read_bytes()) if q['h']==r['h'])
assert (r['cfg'],r['code'],r['cfgProof'])==(prior['cfg'],prior['code'],prior['header'])
assert [[q['section'],q['digest'],q['worldBodyNullSpan']] for q in r['sources']]==prior['primary']
assert not any(q['scope']['bodies'] for q in r['sources'])
assert all(q['guarded'] for q in r['states'])
steps=[v for q in r['states'] for v in q['steps']]
assert len(steps)==prior['historyStages'] and all(not q['scope']['bodies'] for q in steps)
inventory=json.loads((S/'EXP2082/inventory.json').read_bytes())
assert not any(e.get('fileSHA256')==r['h'] for rr in inventory.values() if isinstance(rr,list) for e in rr if isinstance(e,dict))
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
    assert sq(N)>0 and R>0
    if s['type']=='PLANE':
        A=vec(s,'normal');O=vec(s,'pvec');assert sq(A)>0
        signed=dot(dis(C,O),A)
        h=sq(cross(N,A))
        delta=signed*signed/sq(A) if not h and signed else None
        return dict(model='geometric circle in saved normal plane',
                    status='whole carrier' if not h and not signed else 'parallel disjoint' if not h else 'no open arc',
                    squaredOffsetMetre2Bin=bin2(delta) if delta is not None else None,
                    distanceVsOwnFaceWord=cmp(delta,faceWord) if delta is not None else None,
                    distanceVsOwnEdgeWord=cmp(delta,edgeWord) if delta is not None else None,
                    distanceVsSeparateBodyLinear=cmp(delta,bodyWord) if delta is not None else None,
                    rawAffineNoOpenArc=bool(signed or dot(X,A) or dot(cross(N,X),A)))
    if s['type'] in ('CYLINDER','CONE'):
        A=vec(s,'axis');O=vec(s,'pvec');assert sq(A)>0
        d=dis(C,O); a=dot(d,A); D=sq(cross(d,A))/sq(A)
        coax=not D and not any(cross(N,A))
        if coax and s['type']=='CYLINDER':
            R0,=vec(s,'radius');assert R0>0
            gap=abs(R-R0)
            return dict(model='geometric cylinder axis line; geometric circle',status='parallel disjoint' if gap else 'whole carrier',
                        radialGapMetreBin=bin2(gap) if gap else None,
                        rawFramesOrthonormal=sq(A)==sq(N)==sq(X)==sq(vec(s,'x_axis'))==1 and not dot(N,X) and not dot(A,vec(s,'x_axis')))
        if coax and s['type']=='CONE':
            return dict(status='literal cone radius law withheld',exactUnitAxis=sq(A)==1)
        if s['type']=='CYLINDER' and sq(N)==sq(X)==1 and not dot(N,X):
            # Rational tests at antipodes; any strict witness rules out identity.
            Y=cross(N,X);R0,=vec(s,'radius')
            vals=[sq(cross(tuple(d[i]+v*R*w[i] for i in range(3)),A))/sq(A)-R0*R0 for w in (X,Y) for v in (-1,1)]
            return dict(model='geometric cylinder axis line and exact orthonormal circle',
                        status='no open arc' if any(vals) else 'cardinal control only')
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
    for f in sorted(group('FACE')):
        F0=G[f];a=G[F0['p']['surface']];assert a['p']['owner']==f
        L=walk(F0['p']['loop'],'LOOP','next')
        assert len(L)==2
        for j in L:
            l=G[j];assert l['p']['face']==f
            k=l['p']['fin'];fin=G[k];p=fin['p']
            assert fin['type']=='FIN' and p['forward']==p['backward']==k and p['loop']==j
            assert p['vertex']==p['next_at_vx']==0
            o=G[p['other']]
            assert o['type']=='FIN' and o['p']['other']==k and o['p']['edge']==p['edge']
            assert {fin['c']['sense'],o['c']['sense']}=={'+','-'}
            e=p['edge']; assert G[e]['p']['fin']==(k if fin['c']['sense']=='+' else o['id'])
            sides[e].append((f,j,k,a['id']))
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
            u=dict(face=f,loop=j,fin=k,support=a,supportType=A['type'],facePrecision=word(G[f],'tolerance'),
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

results=[]
for f,p in zip(r['local'],prior['local'],strict=True):
    assert (f['at'],f['end'],f['digest'])==tuple(p[:3])
    assert f['scope']['bodies']==[p[3]] and f['rawAttributes']==p[4]
    assert p[3]['member']==1 and not p[3]['worldMember']
    if p[3]['atom']==101:
        assert p[3]['faceCount']==946 and f['geometry'] is None
        continue
    assert p[3]['atom']==102 and p[3]['faceCount']==15
    results.append(dict(atom=p[3]['atom'],member=1,frame=f['digest'],offsets=p[:2],schema=f['version'],
                        **run({n['id']:n for n in f['geometry']})))
assert len(results)==1
print(json.dumps(dict(h=r['h'],config=r['cfg'],primary=r['primaryDigest'],local=r['localDigest'],historyStages=len(steps),
                      explicitMemberAtoms=[101,102],frames=results),sort_keys=True,separators=(',',':')))
