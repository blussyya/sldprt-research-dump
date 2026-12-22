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
    loops=[];seen=set();used={e:set() for e in E};otherPrim=[];checks=[]
    def radiuscheck(kind,f,j,e,u,carrier,R,d2):
        assert R>0 and d2>=0
        diff=d2-R*R
        den=2**160
        s0=math.isqrt((d2*den*den).__floor__())
        lo,hi=Q(s0,den),Q(s0+1,den)
        mn,mx=(max(Q(0),lo-R),hi-R) if diff>0 else (max(Q(0),R-hi),R-lo)
        def compare_radius_gap(a):
            if diff>0:return (d2>(R+a)**2)-(d2<(R+a)**2)
            if R<a:return -1
            return (d2<(R-a)**2)-(d2>(R-a)**2)
        def compare(p):
            if p['state']!='positive':return p['state']
            return compare_radius_gap(qword(p['bits']))
        final=None
        if diff:
            assert 0<mn<=mx
            p=bin2(mn)[0]
            while compare_radius_gap(Q(2)**(p+1))>=0:p+=1
            assert compare_radius_gap(Q(2)**p)>=0
            final=[p,p+1]
        checks.append(dict(kind=kind,face=f,fin=j,edge=e,vertex=u,point=P[u]['id'],carrier=carrier,
                           radiusDifferenceSign=(diff>0)-(diff<0),
                           squaredRadiusDifferenceMetre2Bin=bin2(abs(diff)) if diff else None,
                           radialGapMetresDyadicBins=final,
                           localWords=[W[i] for i in (u,f,e)],
                           localWordComparisons=[compare(W[i]) for i in (u,f,e)],
                           bodyLinearComparison=compare(resolution)))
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
                if not line or line['type'] not in ('LINE','CIRCLE'):otherPrim.append([e,line['type'] if line else None])
                if line and line['type']=='LINE':
                    R=vec(line,'pvec');D=vec(line,'direction');assert sq(D)>0
                v=p['vertex'];w=o['p']['vertex']
                q=G[p['forward']]['p']; assert q['backward']==j and G[q['other']]['p']['vertex']==v
                live=f==44
                if live:
                    assert a['type']=='CYLINDER' and sq(N)==1
                    R0,=vec(a,'radius')
                    for u in (w,v):
                        assert u in point
                        radiuscheck('cylinder',f,j,e,u,a['id'],R0,sq(cross(dis(point[u],O),N)))
                    if e in (255,261):
                        assert line['type']=='CIRCLE'
                        n=vec(line,'normal');o0=vec(line,'centre');r0,=vec(line,'radius')
                        x=vec(line,'x_axis')
                        assert sq(n)==sq(x)==1 and not dot(n,x) and not any(cross(n,N))
                        assert not any(cross(dis(o0,O),N)) and r0==R0
                        for u in (w,v):
                            dp=dis(point[u],o0);assert not dot(dp,n)
                            radiuscheck('circle',f,j,e,u,line['id'],r0,sq(dp))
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
    return dict(topology=dict(regions=region,shells=sorted(shell),loops=loops,edges=E,vertices=V),
                face44PrecisionChecks=checks,otherPrimaries=sorted(set(tuple(a) for a in otherPrim)),
                precisionRoster=sorted(W.values(),key=lambda w:(w.get('field',''),w.get('id',0))),
                bodyLinearSeparate=resolution,bodySize=bodySize)

S=Path(sys.argv[1])
inv=json.loads((S/'EXP2082/inventory.json').read_bytes())['solids']
rr=json.load(sys.stdin);assert len(rr)==2
p2241=json.loads((S/'EXP2241/proof.json').read_bytes())
p2245=json.loads((S/'EXP2245/proof.json').read_bytes())['sources']
p2166=json.load(lzma.open(S/'EXP2166/proof.json.xz'))['sources']
for z in rr:
    assert not any(a['fileSHA256']==z['h'] for a in inv)
    g=z.pop('geometry')
    own=lambda f:f['h']==z['h'] and f['config']==z['cfg'] and f['body']==z['body'] and f['frame']==z['frame']
    if g is None:
        prior,=[f for f in p2241['sources'] if own(f) and f['face']==278]
        assert 'finPointOffCircle' in prior['failedBoundaryTests']['266']
        z['priorRefusal']=dict(experiment=2241,face=278,edge=266,reason='finPointOffCircle')
        continue
    z.update(run({a['id']:a for a in g}))
    old=[f for f in p2245 if own(f) and f['face'] in (280,289)]
    assert len(old)==2 and all(any('finPointOffPlane' in v for v in f['failedLineTests'].values()) for f in old)
    z['priorPlanarRefusalFaces']=[f['face'] for f in old]
    prior,=[f for f in p2166 if own(f)]
    pos=[f for f in prior['results'] if f['edge'] in (255,261)]
    assert len(pos)==2 and all(any(not p[1] for p in f['points']) for f in pos)
    z['priorCircleRefusalEdges']=[f['edge'] for f in pos]
print(json.dumps(sorted(rr,key=lambda x:x['h']),sort_keys=True,separators=(',',':')))
