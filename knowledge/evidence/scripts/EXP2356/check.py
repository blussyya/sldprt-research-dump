import lzma
import hashlib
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
    loops=[];seen=set();used={e:set() for e in E};carrierBounds={};circleUses=[]
    sig=lambda z:1 if z=='+' else -1 if z=='-' else None
    def signed(n):
        v=sig(n['c']['sense']);assert v is not None;return v
    def contract(line,a,f,j,e,loop,v,w):
        k=line['type'];s=a['type'];sense=signed(line)*signed(G[j])
        D=dict(fin=j,edge=e,peerFin=G[j]['p']['other'],curve=line['id'],curveType=k,
               finSense=G[j]['c']['sense'],curveSense=line['c']['sense'],surface=a['id'],
               startVertex=w if w else None,endVertex=v if v else None)
        if k=='LINE':
            assert v and w and v!=w and s=='PLANE'
            p=vec(line,'pvec');d=vec(line,'direction');n=vec(a,'normal');o=vec(a,'pvec');assert sq(d)>0 and sq(n)>0
            A=point[w];B=point[v];assert not any(cross(dis(A,p),d)) and not any(cross(dis(B,p),d))
            assert not dot(dis(p,o),n) and not dot(d,n)
            j0=next(i for i,x in enumerate(d) if x)
            ta,tb=[(q[j0]-p[j0])/d[j0] for q in (A,B)]
            assert (tb>ta)-(tb<ta)==sense
            h=hashlib.sha256(json.dumps([str(x) for x in sorted((ta,tb))],separators=(',',':')).encode()).hexdigest()
            z=dict(kind='literal LINE between own FIN vertices',tIntervalDigest=h,
                   exactDirectionUnit=sq(d)==1,squaredLengthMetre2Bin=bin2(sq(dis(A,B))))
            D.update(startPoint=P[w]['id'],endPoint=P[v]['id'],traversalParameterSign=sense)
        else:
            assert k=='CIRCLE' and v==w==0 and G[j]['p']['forward']==G[j]['p']['backward']==j
            C=vec(line,'centre'); n=vec(line,'normal');X=vec(line,'x_axis');R,=vec(line,'radius')
            assert sq(n)==sq(X)==1 and not dot(n,X) and R>0
            if s=='PLANE':
                m=vec(a,'normal');o=vec(a,'pvec')
                assert sq(m)>0 and not any(cross(m,n)) and not dot(dis(C,o),m)
            else:
                assert s=='CYLINDER'
                m=vec(a,'axis');o=vec(a,'pvec');R0,=vec(a,'radius')
                assert sq(m)==1 and not any(cross(m,n)) and not any(cross(dis(C,o),m)) and R==R0
            z=dict(kind='full unit-frame geometric circle per prior solid certificate',
                   radiusMetreBin=bin2(R),explicitAngularInterval=False)
            D.update(traversalParameterSign=sense,loopSingleton=True,rawNullEndpoints=True,
                     circleNormalVsSupportDirection=1 if dot(n,m)>0 else -1)
            circleUses.append([f,loop,e,j,a['id']])
        if e in carrierBounds:assert carrierBounds[e]==z
        else:carrierBounds[e]=z
        return D
    for f in sorted(group('FACE')):
        F0=G[f];a=G[F0['p']['surface']]
        assert a['type'] in ('PLANE','CYLINDER') and a['p']['owner']==f
        N=vec(a,'normal' if a['type']=='PLANE' else 'axis');O=vec(a,'pvec');assert sq(N)>0
        for L in walk(F0['p']['loop'],'LOOP','next'):
            l=G[L];assert l['p']['face']==f
            seq=[];ordered=[];j=l['p']['fin']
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
                ordered.append(contract(line,a,f,j,e,L,v,w))
                j=p['forward']
            assert j==seq[0]
            loops.append(dict(face=f,faceSense=F0['c']['sense'],surface=a['id'],surfaceType=a['type'],surfaceSense=a['c']['sense'],loop=L,fins=ordered))
    assert seen==group('FIN') and all(len(L)==2 for L in used.values())
    assert {o['loop'] for o in loops}==group('LOOP')
    for v in V:
        same={j for j in seen if G[j]['p']['vertex']==v}
        root=G[v]['p']['fin']; J=set()
        while root and root not in J:
            assert root in same
            J.add(root);root=G[root]['p']['next_at_vx']
        assert J==same and root in (0,G[v]['p']['fin'])
    return dict(shellRoutes=F,topology=dict(regions=region,shells=sorted(shell),edges=E,vertices=V,faces=len(group('FACE'))),
                orderedLoops=loops,finiteCarrierBounds=carrierBounds,precisionRoster=sorted(W.values(),key=lambda w:(w.get('field',''),w.get('id',0))),
                localToleranceStates=dict(collections.Counter(w['state'] for w in W.values())),bodyLinearSeparate=resolution,
                bodySize=bodySize)
S=Path(sys.argv[1])
rr=json.load(sys.stdin);assert len(rr)==3
for z in rr:
    g=z.pop('geometry')
    z.update(run({a['id']:a for a in g}))
print(json.dumps(sorted(rr,key=lambda x:x['h']),sort_keys=True,separators=(',',':')))
