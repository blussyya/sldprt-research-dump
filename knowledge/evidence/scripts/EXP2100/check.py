from pathlib import Path
from collections import Counter
import json
import sys

S=Path(sys.argv[1]).resolve()
E=S/'EXP2097/check.py'
txt=E.read_text()
exec(compile(txt[:txt.index('raw=json.load')],str(E),'exec'))
Q=S/'EXP1982/check.py'
src=Q.read_text()
exec(compile(src[src.index('def noempty'):src.index('def audit')],str(Q),'exec'))
traces={r['curve']:r for r in json.load(open(S/'EXP2097/proof.json'))}

def point(h):
    assert len(h)==48
    return tuple(F(x) for x in struct.unpack('>3d',bytes.fromhex(h)))

f,=json.load(sys.stdin)
assert tuple(f[k] for k in ('h','stream','frame','expandedDigest','streamDigest'))==tuple(p2090[k] for k in ('h','stream','frame','expandedDigest','streamDigest'))
spline={x['curve']:x for x in f['spline']}
assert set(spline)==set(past)==set(traces)
C=Counter();out=[]
for t in f['topology']:
    r=past[t['intersection']]
    q=traces[t['intersection']]
    g=spline.pop(t['intersection'])
    assert {k:v for k,v in r.items() if k!='priorOriginalSideTangentControl'} == {
          **t,'fin':[{a:b for a,b in v.items() if a!='privateXYZ'}for v in t['fin']]}
    B,V=surface(g)
    U,d,n,I,E=B[0]
    K,p,m,IV,EV=B[1]
    assert (d,p,m)==(3,1,2) and not g['rat'] and not any(k['periodic']for k in g['axes'])
    lane=q['vBoundary']
    assert lane in (0,1) and IV==EV==(K[p],K[m])
    assert words(g['data'])[3]==K[p+lane]
    assert E==(U[d],U[n]) and U[d]<=I[0]<I[1]<=U[n]
    controls=V[lane::2]
    O,N=map(words,g['plane'])
    assert len(controls)==n
    assert all(k[3]==1 and dot(N,tuple(v-o for v,o in zip(k[:3],O,strict=True)))==0 for k in controls)
    S0=[]
    for w in t['fin']:
        C['endpointUses']+=1
        assert w['auxiliary'] is None and w['uv'] is None and w['point'] is not None
        X=point(w['privateXYZ'])
        side=dot(N,tuple(v-o for v,o in zip(X,O,strict=True)))
        assert bool(side)==(not w['pointPlane']['zero'])
        fin=dict(fin=w['fin'],sense=w['sense'],point=w['point'],vertex=w['vertex'],plane=w['pointPlane'])
        if side:
            C['offPlaneUses']+=1
            fin['refused']='exact literal peer-plane exclusion'
            S0.append(fin)
            continue
        C['inPlaneUses']+=1
        modes={}
        ext={}
        R0={}
        for name,(l,h) in [('extended',E),('original',I)]:
            nodes=[]
            boundary=set()
            interior=0
            flat=[]
            for j in range(d,n):
                a,b=max(U[j],l),min(U[j+1],h)
                if a>=b:continue
                assert a==U[j] and b==U[j+1]
                if j in ext:
                    assert name=='original'
                    degree,z=ext[j]
                else:
                    W=controls[j-d:j+1]
                    loc=[F(k,d)for k in range(d+1)]
                    projections=[]
                    for s in loc:
                        x=a+(b-a)*s
                        y=deboor(U,d,j,x,W)
                        basis0,_=basis(U,d,j,x)
                        assert y==tuple(sum(z*w[k]for z,w in zip(basis0,W,strict=True))for k in range(4))
                        projections.append(tuple(y[k]-X[k]*y[3]for k in range(3)))
                    grid=[[F(comb(d,k))*s**k*(1-s)**(d-k)for k in range(d+1)]for s in loc]
                    P=[power(solve(grid,list(v)))for v in zip(*projections)]
                    for s in (F(1,7),F(1,2),F(6,7)):
                        y=deboor(U,d,j,a+(b-a)*s,W)
                        assert [val(z,s)for z in P]==[y[k]-X[k]*y[3]for k in range(3)]
                    common=[]
                    for z0 in P:common=gcd(common,z0)
                    degree=len(common)-1
                    z=counts(common)
                    ext[j]=(degree,z)
                if z['left']:boundary.add(a)
                if z['right']:boundary.add(b)
                if z['all']:flat.append(j)
                else:interior+=z['inside']
                nodes.append([j,degree,z])
            assert [r0[0]for r0 in nodes]==[r0[0]for r0 in q[name]]
            total=len(boundary)+interior
            modes[name]=dict(spans=nodes,distinctBoundaryHits=len(boundary),interiorRoots=interior,
                             constantEqualSpans=flat,totalRootCount=None if flat else total,
                             literalFirst=l in boundary,literalLast=h in boundary)
            R0[name]=total
            C[name+'CellTests']+=len(nodes)
            C[name+'ConstantGcd']+=sum(p0[1]==0 for p0 in nodes)
            if total:C[name+'UsesWithRoots']+=1
        fin['runs']=modes
        S0.append(fin)
    paired={k:all(v.get('runs',{}).get(k,{}).get('totalRootCount')==1 for v in S0)for k in ('original','extended')}
    C['edges']+=1
    u=words(g['data'])[2]
    k=q['sampledCell'];l,h=U[k:k+2]
    assert l<u<h and E[0]<=u<=E[1] and not I[0]<=u<=I[1]
    ctrl=controls[k-d:k+1]
    X0=deboor(U,d,k,u,ctrl)
    nodes=[F(j,d)for j in range(d+1)]
    M=[[F(comb(d,j))*x**j*(1-x)**(d-j)for j in range(d+1)]for x in nodes]
    vals0=[deboor(U,d,k,l+(h-l)*x,ctrl)for x in nodes]
    p0=[power(solve(M,[z[j]-X0[j]*z[3]for z in vals0]))for j in range(3)]
    com=[]
    for v in p0:com=gcd(com,v)
    chk=counts(com)
    assert com and not val(com,(u-l)/(h-l)) and chk['inside']>=1
    C['constructedSampleInteriorControls']+=1
    out.append(dict(edge=t['owner'],inter=t['intersection'],spline=t['spline'],plane=t['plane'],
                    pairedUniqueParameters=paired,controlCell=k,positiveInteriorControl=chk,parts=S0,storedFINPcurves=False))
assert not spline and C['edges']==7 and C['endpointUses']==14
print(json.dumps(dict(source=f['expandedDigest'],h=f['h'],config=f['config'],stream=f['stream'],frame=f['frame'],counts=C,rows=out),
                 sort_keys=True,separators=(',',':')))
