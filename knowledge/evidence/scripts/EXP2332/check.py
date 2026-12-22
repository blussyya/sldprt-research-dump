from pathlib import Path
import sys
S=Path(sys.argv[1])
p=S/'EXP2327/check.py'
s=p.read_text()
exec(compile(s.split('\nprior={',1)[0],str(p),'exec'),globals())

def hull(Q1):
    return min(z[0] for z in Q1),max(z[1] for z in Q1)

def difference(a,b):
    return add(a,neg(b))

def intersect(a,b):
    lo=max(a[0],b[0]); hi=min(a[1],b[1])
    assert lo<=hi
    return lo,hi

def component_hull(P):
    return [hull(z) for z in zip(*P)]

def vector_differences(P,K,d):
    return [[mul(difference(b,a),pt(Q(d)/(K[i+d+1]-K[i+1]))) for a,b in zip(a,b)]
            for i,(a,b) in enumerate(zip(P,P[1:])) if K[i+d+1]>K[i+1]]

def with_parameter_change(result,derivative,delta):
    return [add(x,mul(delta,d)) for x,d in zip(result,derivative)]

def signed_sec_box(g,shape,param,literal_uv):
    degree,n,K,canonical,_=shape
    assert g['dim']==2 and not g['rational'] and degree==2
    pt0,=F(param)
    interval=intersect(rounding(bits(param)[0])[:2],canonical)
    assert interval[0]<=pt0<=interval[1]
    assert all(K.count(k)<=degree for k in set(K) if canonical[0]<k<canonical[1] and interval[0]<=k<=interval[1])
    j,B=boor(shape,pt0)
    assert (j,B)==cox(shape,pt0)
    raw=bits(g['c'])
    P=[tuple(rounding(w)[:2] for w in raw[k:k+2]) for k in range(0,len(raw),2)]
    assert len(P)==n
    base=[sum_boxes(mul(pt(a),p[k]) for a,p in zip(B,P[j:j+degree+1])) for k in range(2)]
    vel=component_hull(vector_differences(P,K,degree))
    box=with_parameter_change(base,vel,difference(interval,pt(pt0)))
    assert all(a<=s<=b for (a,b),s in zip(box,literal_uv))
    return box

def with_shift(X,Y,P,domain,delta):
    lo,hi=domain
    D=vector_differences(P,(lo,)*4+(hi,)*4,3)
    C=vector_differences(D,(lo,)*3+(hi,)*3,2)
    assert len(D)==3 and len(C)==2
    return with_parameter_change(X,component_hull(D),delta),with_parameter_change(Y,component_hull(C),delta)

def inspect_model(X,Y,v,D,off):
    N=[add(mul(Y[j],D[k]),neg(mul(Y[k],D[j]))) for j,k in [(1,2),(2,0),(0,1)]]
    Z=[sq(x) for x in N]
    lo=sqrt_bounds(sum(q[0] for q in Z))[0]
    hi=sqrt_bounds(sum(q[1] for q in Z))[1]
    if not lo>0:return None
    return [add(add(x,mul(v,d)),mul(mul(off,n),(1/hi,1/lo))) for x,d,n in zip(X,D,N)]

prior={(r['edge'],r['end']):r for r in json.loads((S/'EXP2327/proof.json').read_bytes())}
out=[]
for r in json.load(sys.stdin):
    for u in r['uses']:
        k=r['h'],u.get('edge')
        if k not in expected:continue
        q=expected.pop(k); s=u['input'];t=s['swept'];C=u['carrier']
        assert (r['expanded'],u['fin'],u['face'],u['pointIds'])==(q['frame'],q['fin'],q['face'],points[r['h'],u['edge'],u['fin']])
        assert all(C[k]==v for k,v in q['carrier'].items() if k!='endpointVerdict')
        d=t['data']
        M=section_model(d)
        (degree,n,K,domain,_),P,meta=M
        lo,hi=domain
        assert degree==3 and n==4 and not d['rational'] and K==(lo,)*4+(hi,)*4 and d['dim']==3
        W=bits(d['c'])
        assert len(W)==12
        control=[tuple(rounding(w)[:2] for w in W[i:i+3]) for i in (0,3,6,9)]
        D=[rounding(w)[:2] for w in bits(t['direction'])]
        off=rounding(bits(C['offsetWord'])[0])[:2]
        if C['basisSense']=='-':off=neg(off)
        g=s['uv']
        g1,_=logical_axis(dict(g,degree=g['d'],nVerts=g['n'],mults=g['mult']))
        assert g1 is not None
        sh,V=curve(dict(g,knots=g1['knots'],mult=g1['mults']))
        for i,param in enumerate(s['par']):
            p0,=F(param); a,v=V(p0); z=(a-lo)/(hi-lo); h=1-z
            assert 0<=z<=1
            W=[h**3,3*h*h*z,3*h*z*z,z**3]
            D1=[x/(hi-lo) for x in [-3*h*h,3*h*h-6*h*z,6*h*z-3*z*z,3*z*z]]
            X,Y=coord_jet(W,D1,[tuple(x)+(pt(Q(1)),) for x in control])
            r0=joint_enclosure(X,Y,v,D,off)
            targets=dict(ownTrimCell=[rounding(w)[:2] for w in bits(s['trim'][i])],
                         ownFinPoint=list(map(pt,F(s['fin'][i]))),
                         ownFinCells=[rounding(w)[:2] for w in bits(s['fin'][i])])
            assert all(separation(r0,t)==prior[u['edge'],i]['outcomes']['allThree'][k] for k,t in targets.items())
            U,V2=signed_sec_box(g,sh,param,(a,v))
            admitted=intersect(domain,U)
            delta=difference(admitted,pt(a))
            X2,Y2=with_shift(X,Y,control,domain,delta)
            r1=inspect_model(X2,Y2,V2,D,off)
            if r1 is not None:
                assert contains(r1,r0)
            out.append(dict(frame=r['expanded'],edge=u['edge'],end=i,
                            uvEnclosureOnlyPartlyCanonical=U!=admitted,
                            regular=r1 is not None,outcomes={k:separation(r1,t) for k,t in targets.items()} if r1 else {}))
assert len(out)==4 and not expected
print(json.dumps(sorted(out,key=lambda r:(r['edge'],r['end'])),sort_keys=True,separators=(',',':')))
