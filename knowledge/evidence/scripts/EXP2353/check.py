import lzma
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
    region=walk(B['p']['region'],'REGION','next','previous');assert set(region)==group('REGION')
    shell=set();F={}
    for i in region:
        n=G[i];assert n['p']['body']==b
        for j in walk(n['p']['shell'],'SHELL','next'):
            a=G[j];assert j not in shell and a['p']['region']==i and a['p']['body'] in (0,b)
            shell.add(j)
            for head,nxt,prv,role in [('face','next','previous','shell'),('front_face','next_front','previous_front','front_shell')]:
                roster=walk(a['p'][head],'FACE',nxt,prv)
                assert all(G[f]['p'][role]==j for f in roster)
                if roster:
                    assert role not in F;F[role]=(i,j,roster)
    assert shell==group('SHELL') and len(shell)==2
    assert set(F['shell'][2])==set(F['front_shell'][2])==group('FACE')
    assert F['shell'][:2]!=F['front_shell'][:2] and sorted(G[i]['c']['type'] for i in region)==['S','V']
    assert B['p']['shell']==F['shell'][1]
    E=walk(B['p']['edge'],'EDGE','next','previous'); V=walk(B['p']['vertex'],'VERTEX','next','previous')
    assert set(E)==group('EDGE') and set(V)==group('VERTEX')
    for i in E+V:assert G[i]['p']['owner']==b
    P={i:G[G[i]['p']['point']] for i in V}
    for i,p in P.items():assert p['type']=='POINT' and p['p']['owner']==i
    point={i:vec(p,'pvec') for i,p in P.items()}
    assert len(set(point.values()))==len(V)
    W={i:word(G[i],'tolerance') for i in E+V+sorted(group('FACE'))}
    resolution=word(B,'res_linear')
    bodySize=word(B,'res_size')
    loops=[];seen=set();used={e:set() for e in E};counts=collections.Counter();first={};ringUses={}
    def fail(k,**r):
        counts[k]+=1;first.setdefault(k,r)
    def inspect(g,u,E,F,j):
        n=G[g];t=n['type'];p=point[u]
        ids=dict(edge=E,face=F,vertex=u,point=P[u]['id'],fin=j,carrier=g)
        if t=='LINE':
            d=vec(n,'direction');assert sq(d)>0
            x=sq(cross(dis(p,vec(n,'pvec')),d))/sq(d)
            kind='pointOffLine'; scale='squaredDistanceMetre2Bin'
        elif t=='PLANE':
            d=vec(n,'normal');assert sq(d)>0
            x=dot(dis(p,vec(n,'pvec')),d)**2/sq(d)
            kind='pointOffPlane'; scale='squaredDistanceMetre2Bin'
        elif t=='CYLINDER':
            d=vec(n,'axis');m,=vec(n,'radius');assert sq(d)>0 and m>0
            x=abs(sq(cross(dis(p,vec(n,'pvec')),d))/sq(d)-m*m)
            kind='pointOffGeometricCylinder';scale='squaredRadiusDifferenceMetre2Bin'
        elif t=='CIRCLE':
            d=vec(n,'normal');m,=vec(n,'radius');assert sq(d)>0 and m>0
            q=dis(p,vec(n,'centre'))
            x=abs(sq(q)-m*m);kind='pointOffGeometricCircle';scale='squaredRadiusDifferenceMetre2Bin'
            u0=dot(q,d)**2/sq(d)
            if u0:fail(kind,**ids,squaredDistanceToCirclePlaneMetre2Bin=bin2(u0))
        else:assert False
        counts['tested'+t]+=1
        if x:fail(kind,**ids,**{scale:bin2(x)})
    def line_support(line,surf,E,F,j):
        p=vec(line,'pvec');d=vec(line,'direction');O=vec(surf,'pvec')
        n=vec(surf,'normal' if surf['type']=='PLANE' else 'axis');assert sq(n)>0 and sq(d)>0
        if surf['type']=='PLANE':
            strict=bool(dot(d,n) or dot(dis(p,O),n))
        else:
            D=cross(d,n);R,=vec(surf,'radius')
            strict=bool(sq(D) or sq(cross(dis(p,O),n))-R*R*sq(n))
        if strict:fail('lineCannotLieOnSupportOpenInterval',edge=E,face=F,line=line['id'],support=surf['id'],fin=j)
    for f in sorted(group('FACE')):
        F0=G[f];a=G[F0['p']['surface']]
        assert a['type'] in ('PLANE','CYLINDER') and a['p']['owner']==f
        N=vec(a,'normal' if a['type']=='PLANE' else 'axis');O=vec(a,'pvec');assert sq(N)>0
        for L in walk(F0['p']['loop'],'LOOP','next'):
            l=G[L];assert l['p']['face']==f
            seq=[];j=l['p']['fin']
            while j not in seq:
                assert j not in seen and j in group('FIN')
                seen.add(j);seq.append(j);p=G[j]['p'];o=G[p['other']]
                assert o['type']=='FIN' and o['p']['other']==j and o['p']['edge']==p['edge']
                assert p['loop']==L and not p['curve'] and not o['p']['curve']
                assert {G[j]['c']['sense'],o['c']['sense']}=={'+','-'}
                e=p['edge']; used[e].add(j);E0=G[e];assert E0['p']['fin']==(j if G[j]['c']['sense']=='+' else o['id'])
                line=G.get(E0['p']['curve']);assert not line or line['p'].get('owner')==e

                if line and line['type']=='LINE':
                    R=vec(line,'pvec');D=vec(line,'direction');assert sq(D)>0
                v=p['vertex'];w=o['p']['vertex']
                q=G[p['forward']]['p']; assert q['backward']==j and G[q['other']]['p']['vertex']==v
                assert line and line['type'] in ('LINE','CIRCLE')
                for u in (w,v):
                    if u:
                        inspect(a['id'],u,e,f,j)
                        if G[j]['c']['sense']=='+':inspect(line['id'],u,e,f,j)
                    else:counts['literalNullEndpoint']+=1
                if line['type']=='LINE':
                    counts['wholeLineSupportUses']+=1
                    line_support(line,a,e,f,j)
                else:
                    assert line['type']=='CIRCLE' and v==w==0 and len(seq)==1 and p['forward']==j
                    ringUses.setdefault(e,[]).append(dict(circle=line['id'],face=f,support=a['id'],fin=j))
                j=p['forward']
            assert j==seq[0]
            loops.append([f,L,seq])
    assert seen==group('FIN') and all(len(L)==2 for L in used.values())
    assert {L for _,L,_ in loops}==group('LOOP')
    for v in V:
        same={j for j in seen if G[j]['p']['vertex']==v}
        root=G[v]['p']['fin']; J=set()
        while root and root not in J:
            assert root in same
            J.add(root);root=G[root]['p']['next_at_vx']
        assert J==same and root in (0,G[v]['p']['fin'])
    return dict(topology=dict(regions=region,shells=sorted(shell),loops=len(loops),edges=len(E),vertices=len(V),faces=len(group('FACE'))),
                incidenceCounts=dict(counts),firstExactFailureByKind=first,
                localToleranceStates=dict(collections.Counter(w['state'] for w in W.values())),bodyLinearSeparate=resolution,
                ringUses=ringUses,typedFaces=dict(collections.Counter(G[G[i]['p']['surface']]['type'] for i in group('FACE'))),
                typedEdges=dict(collections.Counter(G[G[i]['p']['curve']]['type'] for i in E)))

S=Path(sys.argv[1])
inv=json.loads((S/'EXP2082/inventory.json').read_bytes())['solids']
rr=json.load(sys.stdin);assert len(rr)==6
rings=json.load(lzma.open(S/'EXP2156/proof.json.xz'))['sources']
for z in rr:
    assert not any(a['fileSHA256']==z['h'] for a in inv)
    g=z.pop('geometry')
    z.update(run({a['id']:a for a in g}))
    assert z['typedFaces']==z['pinnedFaces'] and z['typedEdges']==z['pinnedEdges']
    assert not z['firstExactFailureByKind']
    old,=[x for x in rings if x['h']==z['h'] and x['frame']==z['frame'] and x['body']==z['body']
          and x['config']==z['cfg'] and x['stream']==z['stream']]
    U=z.pop('ringUses')
    assert set(U)=={x['edge'] for x in old['results']}
    strict=[]
    for x in old['results']:
        v=U[x['edge']]
        assert len(v)==2 and all(y['circle']==x['circle'] for y in v)
        assert {(y['face'],y['fin'],y['surface']) for y in x['uses']}=={(y['face'],y['fin'],y['support']) for y in v}
        for y in x['uses']:
            if y['status']=='strictWholeLocusMismatch':
                strict.append(dict(edge=x['edge'],circle=x['circle'],face=y['face'],support=y['surface'],fin=y['fin'],
                                   type=y['type'],witnessSigns=y['witnessSigns']))
    assert strict
    z['priorExactRingRefusals']=strict
old=json.loads((S/'EXP2091/proof.json').read_bytes())
planar=dict((reason,n) for group,reason,n in old['counts'] if group=='net')
assert len(old['allOutsideInventory'])==57 and sum(planar.values())==49
print(json.dumps(dict(previousPlanarNet=planar,freshMixedNet=sorted(rr,key=lambda x:x['h'])),sort_keys=True,separators=(',',':')))
