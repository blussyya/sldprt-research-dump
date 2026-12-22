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
    loops=[]; seen=set(); used={e:set() for e in E}; planeMiss=[]; lineMiss=[]; supports=set()
    def visit(lid,k,v,kind,d,carrier):
        if not d:return
        f=G[k]['p']['edge'];n=G[lid]['p']['face']
        local=[v,n if kind=='plane' else f]
        entry=dict(face=n,loop=lid,fin=k,edge=f,vertex=v,point=P[v]['id'],carrier=carrier,
                   squaredDistanceMetre2Bin=bin2(d),localWordComparisons=[cmp(d,W[j]) for j in local],
                   bodyLinearComparison=cmp(d,resolution))
        (planeMiss if kind=='plane' else lineMiss).append(entry)
    for f in sorted(group('FACE')):
        F0=G[f];a=G[F0['p']['surface']]
        assert a['type']=='PLANE' and a['p']['owner']==f
        N=vec(a,'normal');O=vec(a,'pvec');assert sq(N)>0
        L,=walk(F0['p']['loop'],'LOOP','next')
        l=G[L];assert l['p']['face']==f
        seq=[];j=l['p']['fin']
        while j not in seq:
            assert j not in seen and j in group('FIN')
            seen.add(j);seq.append(j);p=G[j]['p'];o=G[p['other']]
            assert o['type']=='FIN' and o['p']['other']==j and o['p']['edge']==p['edge']
            assert p['loop']==L and not p['curve'] and not o['p']['curve']
            assert {G[j]['c']['sense'],o['c']['sense']}=={'+','-'}
            e=p['edge']; used[e].add(j);E0=G[e];assert E0['p']['fin']==(j if G[j]['c']['sense']=='+' else o['id'])
            line=G[E0['p']['curve']];assert line['type']=='LINE' and line['p']['owner']==e
            R=vec(line,'pvec');D=vec(line,'direction');assert sq(D)>0
            v=p['vertex'];w=o['p']['vertex']
            q=G[p['forward']]['p']; assert q['backward']==j and G[q['other']]['p']['vertex']==v and v!=w
            direct=dot(N,D);origin=dot(N,dis(R,O))
            rel='oneIntersection' if direct else 'parallelDisjoint' if origin else 'entireLineInPlane'
            offbin=bin2(origin**2/sq(N)) if rel=='parallelDisjoint' else None
            supports.add((e,f,line['id'],a['id'],rel,offbin))
            for u in (w,v):
                visit(L,j,u,'plane',dot(dis(point[u],O),N)**2/sq(N),a['id'])
            if G[j]['c']['sense']=='+':
                for u in (w,v):visit(L,j,u,'line',sq(cross(dis(point[u],R),D))/sq(D),line['id'])
            j=p['forward']
        assert j==seq[0] and len(seq)>=3
        loops.append([f,L,seq])
    assert seen==group('FIN') and all(len(L)==2 for L in used.values())
    assert {L for _,L,_ in loops}==group('LOOP') and len(V)-len(E)+len(loops)==2
    for v in V:
        same={j for j in seen if G[j]['p']['vertex']==v}
        root=G[v]['p']['fin']; J=set()
        while root and root not in J:
            assert root in same
            J.add(root);root=G[root]['p']['next_at_vx']
        assert J==same and root in (0,G[v]['p']['fin'])
    return dict(topology=dict(regions=region,shells=sorted(shell),loops=loops,edges=E,vertices=V),
                planeMisses=planeMiss,lineMisses=lineMiss,wholeLinePlanePairs=sorted(supports),
                precisionRoster=sorted(W.values(),key=lambda w:(w.get('field',''),w.get('id',0))),
                bodyLinearSeparate=resolution,bodySize=bodySize)

results=[]
for f,p in zip(r['local'],prior['local'],strict=True):
    assert (f['at'],f['end'],f['digest'])==tuple(p[:3])
    assert f['scope']['bodies']==[p[3]] and f['rawAttributes']==p[4]
    assert p[3]['member'] is None and not p[3]['worldMember']
    results.append(dict(atom=p[3]['atom'],frame=f['digest'],offsets=p[:2],schema=f['version'],
                        **run({n['id']:n for n in f['geometry']})))
print(json.dumps(dict(h=r['h'],config=r['cfg'],primary=r['primaryDigest'],local=r['localDigest'],historyStages=len(steps),
                      frames=results),sort_keys=True,separators=(',',':')))
