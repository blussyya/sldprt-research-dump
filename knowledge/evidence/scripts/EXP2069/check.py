from pathlib import Path
from collections import Counter
import sys,json
src=Path(sys.argv[1]).read_text()
exec(src[:src.index('def examine')])
s2=(Path(sys.argv[1]).parent.parent/'EXP1982'/'check.py').read_text()
exec(s2[s2.index('def noempty'):s2.index('def audit')])
prior=json.loads(Path(sys.argv[2]).read_text())
target={r['storedEdge']:r for r in prior['profile'] if r['exactPlane'] and all(not v['sign'] for v in r['exactSavedPlanePoints'])
        and not all(r['rawClampedEndpointMatches'])}
assert len(target)==12
rr=json.load(sys.stdin)
assert len(rr)==120 and all(r['h']==prior['h'] for r in rr)
out=[]
for r in rr:
    k0=r['edge']
    if k0 not in target:continue
    t0=target[k0]
    assert r['status']=='bound 3D B_CURVE' and r['depth']==0 and r['wrapper'] is None and r['params'] is None
    assert r['topology']=='two distinct vertices' and r['basis']>0
    assert t0['endpointUnique'] and t0['auxNull'] and t0['profileTests'][0]['constantAxialTranslation']
    assert {v['type'] for v in r['fs']}=={'PLANE','SWEPT_SURF'}
    assert all(any(v['rawFace']==t0[f] and v['rawSurface']==t0[g] and v['type']==k for v in r['fs'])
        for f,g,k in [('planeFace','plane','PLANE'),('sweptFace','swept','SWEPT_SURF')])
    c=r['c'];d=c['degree'];n=c['nc']
    assert d==3 and c['dim']==3 and not c['rat'] and not c['periodic'] and not c['closed']
    K=[F(v) for v,m in zip(c['knots'],c['mult']) for _ in range(m)]
    C=[vr(c['xyz'][i:i+3]) for i in range(0,3*n,3)]
    H=[q+[F(1)] for q in C]
    assert len(K)==n+4 and K==sorted(K) and K[:4]==[K[d]]*4 and K[-4:]==[K[n]]*4
    chord=sub(C[-1],C[0])
    assert all(dot(sub(b,a),chord)>0 for a,b in zip(C,C[1:]))
    V=list(map(vr,r['vr']))
    pl=next(z['signature'] for z in r['fs'] if z['type']=='PLANE')
    assert all(not dot(sub(u,vr(pl['p'])),vr(pl['a'])) for u in [*C,*V])
    rows=[]
    for i in range(d,n):
        a,b=K[i:i+2]
        if a==b:continue
        Q=bezier(a,b,i,d,K,H)
        assert all(w[3]==1 for w in Q)
        cc=[]
        for v in V:
            P=coeffs_to_fin(Q,v)
            for t in [F(0),F(1,3),F(2,3),F(1)]:
                q=local_cox(K,d,i,a+(b-a)*t)
                assert [val(z,t) for z in P]==sub([dot(q,j) for j in zip(*C)],v)
            g=[]
            for p in P:g=gcd(g,p)
            z=counts(g)
            assert not z['all'] and z['inside']<=1
            cc.append(dict(gcdDegree=len(g)-1,**z))
        if rows:assert all(a['right']==b['left'] for a,b in zip(rows[-1]['endpoints'],cc))
        rows.append(dict(k=i,endpoints=cc))
    found=[]
    for j in [0,1]:
        z=[x['endpoints'][j] for x in rows]
        unique=z[0]['left']+sum(v['right']+v['inside'] for v in z)
        assert unique<=1
        found.append(unique)
    assert len(rows)==t0['priorSpanCount']
    assert [rows[0 if r['flags'][1]=='+' else -1]['endpoints'][0]['left' if r['flags'][1]=='+' else 'right'],
            rows[-1 if r['flags'][1]=='+' else 0]['endpoints'][1]['right' if r['flags'][1]=='+' else 'left']]==t0['rawClampedEndpointMatches']
    orientedOrder=dot(sub(V[1],V[0]),chord)*(1 if r['flags'][1]=='+' else -1)>0
    out.append(dict(edge=t0['edge'],storedEdge=k0,literalTrim='absent: direct nonperiodic basis',basis=r['basis'],
        actualOrderedEndRoots=found,orientedOrder=orientedOrder,properCutCandidate=all(found) and orientedOrder,rows=rows))
assert len(out)==len(target)
print(json.dumps(dict(h=prior['h'],expanded=prior['expanded'],config=prior['config'],code=prior['code'],cases=out),separators=(',',':')))
