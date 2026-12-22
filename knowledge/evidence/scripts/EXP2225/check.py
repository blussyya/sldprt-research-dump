from collections import Counter,defaultdict
from pathlib import Path
from math import inf,nextafter
import json,lzma,struct,sys

S=Path(sys.argv[1]);p=S/'EXP2156/check.py'
exec(compile(p.read_text().split('counts=Counter()',1)[0],str(p),'exec'),globals())
P={r['h']:r for r in json.loads(lzma.decompress((S/'EXP2166/proof.json.xz').read_bytes()))['sources'] if r['code']==18000}

def cell(w):
    raw=bytes.fromhex(w)
    t=struct.unpack('>d',raw)[0]
    q=F(t)
    a,b=(q+F(nextafter(t,-inf)))/2,(q+F(nextafter(t,inf)))/2
    if t==0:
        return (a,q) if raw[0]&128 else (q,b)
    return a,b

def sqband(l,h):
    return (0 if l<=0<=h else min(l*l,h*h)),max(l*l,h*h)

C=Counter();out=[]
for x in json.load(sys.stdin):
    prev=P[x['h']]
    assert x['status']=='boundedNativeRoster' and x['expanded']==prev['frame'] and x['stream']==prev['stream']
    assert x['code']==18000 and x['body']==prev['body'] and x['config']==prev['config']
    old={r['edge']:r for r in prev['results'] if all(u['status']=='exactCompleteRing' for u in r['uses'])}
    grouped={};owners=defaultdict(set);records=[]
    for r in x['rims']:
        C['directCircleEdges']+=1
        if r['edge'] not in old:continue
        q=old[r['edge']]
        if sorted(u['type'] for u in q['uses'])!=['CYLINDER','PLANE']:continue
        assert r['status']=='joined' and r['circle']==q['circle']
        circle=r['source'];M,N,X=(v(circle,k) for k in ('centre','normal','x_axis'))
        assert ortho(N,X)
        j,=[k for k,w in enumerate(N) if w]
        assert abs(N[j])==1
        R,=v(circle,'radius');assert R>0
        c,=[u['surface'] for u in r['uses'] if u['surface']['type']=='CYLINDER']
        c0,cA,cX=(v(c,k) for k in ('pvec','axis','x_axis'))
        assert ortho(cA,cX) and abs(cA[j])==1 and v(c,'radius')==[R]
        assert all(M[k]==c0[k] for k in range(3) if k!=j)
        assert circle['vals']['radius']==c['vals']['radius']
        g=grouped.setdefault(c['id'],(R,cell(c['vals']['radius'][0]),{}))
        assert g[:2]==(R,cell(circle['vals']['radius'][0]))
        for i,u in enumerate(r['uses']):
            k=u['vertex'];assert k==q['uses'][i]['vertex']
            W=u['point'];V=[F(struct.unpack('>d',bytes.fromhex(z))[0]) for z in W]
            # Shared axial word is kept literal; no point gets moved in the source.
            assert V[j]==M[j]
            A=[sqband(a-M[k0],b-M[k0]) for k0,w in enumerate(W) if k0!=j for a,b in [cell(w)]]
            lo,hi=sum(a for a,b in A),sum(b for a,b in A)
            d=sq(sub(V,M))
            assert lo<=d<=hi
            r0=R*R
            verdict='literalExact' if d==r0 else 'fixedRadiusCellsExclude' if not lo<=r0<=hi else (
                    'fixedRadiusStrictInteriorFeasible' if lo<r0<hi else 'fixedRadiusClosedEndpointOnly')
            rec=dict(edge=r['edge'],circle=r['circle'],vertex=k,face=u['face'],cylinder=c['id'],verdict=verdict)
            C[verdict]+=1;records.append(rec)
            if k in g[2]:assert g[2][k]==(j,M[j],lo,hi)
            g[2][k]=(j,M[j],lo,hi);owners[k].add(c['id'])
    groups=[]
    for n,(R,B,W) in sorted(grouped.items()):
        a,b=sqband(*B)
        assert B[0]>0 and a<R*R<b and W
        lo=max(a,*(p[2] for p in W.values()));hi=min(b,*(p[3] for p in W.values()))
        shared=sum(len(owners[k])>1 for k in W)
        z=dict(cylinder=n,vertices=len(W),verticesAlsoOnOtherCylinders=shared,
               fixedRadiusStrictlyFeasibleForAll=all(p[2]<R*R<p[3] for p in W.values()),
               commonRadiusWithinSavedCell='strictInteriorFeasible' if lo<hi else 'closedEndpointOnly' if lo==hi else 'closedCellsExclude')
        groups.append(z)
        C['cylinderGroups']+=1;C['commonRadius:'+z['commonRadiusWithinSavedCell']]+=1
    out.append(dict(h=x['h'],frame=x['expanded'],body=x['body'],config=x['config'],records=records,groups=groups))
assert len(out)==len(P)
print(json.dumps(dict(counts=C,sources=out,signedZeroCellsOneSided=True),sort_keys=True,separators=(',',':')))
