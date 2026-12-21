"""Test the literal cylinder counterpart of each ordered spline chart."""
from collections import Counter
from pathlib import Path
import json,lzma,sys

S=Path(sys.argv[1])
source=S/'EXP2104/interval.py'
code=source.read_text()
exec(compile(code[:code.index('frames=json.load')],str(source),'exec'))
prior={(r['h'],r['stream'],r['frame'],r['curve']):r
       for r in json.loads(lzma.decompress((S/'EXP2079/proof.json.xz').read_bytes()))}
def strict_cylinder_box(p,axis,origin,radius):
    """Find opposite signs at strict interior positions, not an output point."""
    cells=tuple(cell(x,b)for x,b in p)
    _,fn=box(tuple(Q(x)for x,_ in p),axis,origin,radius)
    for d in (2,4,8,12,16):
        gap=Q(1,2**d)
        locations=[(l+gap*(h-l),h-gap*(h-l))for l,h in cells]
        V=[]
        for q in product(*locations):
            assert all(l<v<h for v,(l,h)in zip(q,cells))
            V.append(fn(tuple(v-x for v,x in zip(q,origin))))
        if min(V)<0<max(V):return d
    return None

frames=json.load(sys.stdin)
summary=Counter();out=[]; seen=set()
for fr in frames:
    h=fr['h'];i=fr['stream'];j=fr['frame']
    identity=[fr[k]for k in ('h','code','config','stream','frame','expandedDigest','streamDigest')]
    for c in fr['curves']:
        n=c['count']; xyz=values(c['xyz'])
        assert len(xyz)==3*n
        k=(h,i,j,c['curve'])
        P=prior.get(k)
        if P:
            seen.add(k)
            assert P['chart']==c['chart']and P['data']==c['data']and P['splineSlot']==c['sSlot']
            assert P['support']==c['support'] and P['face']==c['splineFace']
            assert P['source']==fr['expandedDigest'] and P['streamHash']==fr['streamDigest'] and len(P['rows'])==n
        v=[values(c['cylinder'][p])for p in ('o','a','x','r')]
        assert [len(q)for q in v]==[3,3,3,1]
        o,a,x,r=[tuple(Q(y)for y,_ in t)if good(t)else None for t in v]
        assert o is not None and a is not None and r is not None and r[0]>0 and any(a)
        role='nonunit axis' if dot(a,a)!=1 else ('unit orthogonal frame' if x is not None and dot(x,x)==1 and dot(a,x)==0 else 'unit axis unproved basis')
        C=Counter(); rows=[]; limits=[];points=[]; tails=[]
        for side,L in enumerate(c['limits']):
            q=values(L['xyz'])if L and L['xyz']else []
            j0=0 if side==0 else n-1
            q0=[b for _,b in xyz[3*j0:3*j0+3]]
            match=[j for j in range(len(q)//3)if q0==[b for _,b in q[3*j:3*j+3]]]
            limits.append(None if not L else [L['id'],L['type'],match])
        E=c['edge']
        if E:
            for f in E['points']:
                if not f:points.append(None);continue
                pp=[b for _,b in values(f['xyz'])]
                points.append([f['id'],f['fin'],f['vertex'],f['curveSlot'],
                         [j for j in (0,n-1)if [b for _,b in xyz[3*j:3*j+3]]==pp]])
        for j0 in range(n):
            p=xyz[3*j0:3*j0+3]; projected=interpret(p,a,o,r[0])if good(p)else None
            if j0 in (0,n-1)and projected is not None:
                assert interpret(p,tuple(-2*y for y in a),o,r[0])==projected
            rowSide='first' if j0==0 else 'last' if j0==n-1 else 'interior'
            residual=any(s<c['fieldStart']+32*(j0+1) and t>c['fieldStart']+32*j0 for s,t in c['residual'])
            cylinderResidual=any(s<c['fieldStart']+32*j0+16*c['cSlot']+16 and t>c['fieldStart']+32*j0+16*c['cSlot'] for s,t in c['residual'])
            spline=None
            if P:
                t=P['rows'][j0]
                assert t[:2]==[j0,c['fieldStart']+32*j0+16*c['sSlot']]
                spline=t[3]
            exclude=projected is not None and (projected[1] or projected[2])
            C['tested']+=projected is not None
            C['refused']+=projected is None
            C['exact cylinder point']+=projected is not None and projected[0]==0
            C['cylinder interval exclusion']+=bool(exclude)
            C['cylinder interval overlap']+=projected is not None and not exclude
            C['cylinder interval sign disagreement']+=projected is not None and bool(projected[1])!=bool(projected[2])
            C['terminals excluded']+=rowSide!='interior' and bool(exclude)
            C['residual row']+=residual
            C['residual cylinder side']+=cylinderResidual
            C['residual row excluded']+=residual and bool(exclude)
            witness=strict_cylinder_box(p,a,o,r[0])if not P and projected is not None and not exclude else None
            C['strict cylinder-only box witness']+=witness is not None
            if P:
                C['spline exclusions']+=spline=='strictBoxExcluded'
                C['both exclude']+=spline=='strictBoxExcluded' and bool(exclude)
                C['cylinder adds exclusion']+=spline!='strictBoxExcluded' and bool(exclude)
                C['neither excludes']+=spline!='strictBoxExcluded' and not exclude
            if rowSide!='interior':tails.append([j0,projected,spline])
            rows.append([projected,spline,residual,cylinderResidual,witness])
        k0=('curve',h[:8],c['curve'])
        for k1,n0 in C.items():summary[k1]+=n0
        out.append(dict(scope=identity,curve=c['curve'],chart=c['chart'],data=c['data'],support=c['support'],
                        splineFace=c['splineFace'],cylinderFace=c['cylinderFace'],counts=dict(C),basis=role,ownerKind=c['ownerKind'],alternate=c['alternate'],
                        limits=limits,edge=None if E is None else [E['id'],E['body'],E['fins'],points],
                        xyzOffsets=c['xyz'][:2],residual=c['residual'],terminal= tails,rows=rows))
assert seen==set(prior) and len(out)==6
print(json.dumps(dict(counts=dict(summary),curves=out),sort_keys=True,separators=(',',':')))
