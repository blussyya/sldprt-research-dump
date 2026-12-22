from pathlib import Path
import sys
S=Path(sys.argv[1])
EARLIER=Path(sys.argv[3])
p=EARLIER/'check.py'
src=p.read_text()
exec(compile(src.split('\nprior={',1)[0],str(p),'exec'),globals())

def bounded_ratio(a,b):
    assert b[0]>0
    return intersect(div(a,b),(Q(0),Q(1)))

def expand(raw_knots, mults):
    known=F(raw_knots)
    boxes=[rounding(w)[:2] for w in bits(raw_knots)]
    assert len(known)==len(boxes)==len(mults)
    assert all(a[1]<b[0] for a,b in zip(boxes,boxes[1:]))
    return tuple(k for k,m in zip(known,mults) for _ in range(m)),tuple(k for k,m in zip(boxes,mults) for _ in range(m))

def curve_boxes(g,A,par):
    d,n,K,domain,_=A
    assert d==2 and g['dim']==2 and not g['rational']
    sampled,variations=expand(g['knots'],g['mult'])
    assert sampled==K and all(K.count(k)<=d for k in set(K) if domain[0]<k<domain[1])
    u,=F(par)
    P=F(g['c']);C=list(zip(P[::2],P[1::2]))
    wr=bits(g['c']);P1=[tuple(rounding(x)[:2] for x in wr[i:i+2]) for i in range(0,len(wr),2)]
    tcell=rounding(bits(par)[0])[:2]
    allowed=[]
    for j in range(d,n):
        if K[j]==K[j+1]:continue
        low=max(variations[j][0],tcell[0]);up=min(variations[j+1][1],tcell[1])
        if low>up:continue
        T=(low,up)
        ref=max(K[j],min(K[j+1],u))
        W=list(P1[j-d:j+1]); V=list(C[j-d:j+1])
        for r in range(1,d+1):
            for i in range(d,r-1,-1):
                k=j-d+i; q=k+d+1-r
                old=(ref-K[k])/(K[q]-K[k])
                N=bounded_ratio(difference(T,variations[k]),difference(variations[q],variations[k]))
                new=difference(N,pt(old))
                R=[];Z=[]
                for x,y,c,b in zip(W[i-1],W[i],V[i-1],V[i]):
                    u0=add(mul(pt(1-old),difference(x,pt(c))),mul(pt(old),difference(y,pt(b))))
                    r0=(1-old)*c+old*b
                    R.append(add(add(pt(r0),u0),mul(new,difference(y,x))))
                    Z.append(r0)
                W[i]=R; V[i]=Z
        allowed.append(W[-1])
    assert allowed
    return component_hull(allowed),len(allowed)

out=[]
prior={(r['edge'],r['end']):r for r in json.loads((EARLIER/'proof.json').read_bytes())}
for r in json.load(sys.stdin):
    for u in r['uses']:
        k=r['h'],u.get('edge')
        if k not in expected:continue
        q=expected.pop(k); s=u['input'];t=s['swept'];C=u['carrier']
        assert (r['expanded'],u['fin'],u['face'],u['pointIds'])==(q['frame'],q['fin'],q['face'],points[r['h'],u['edge'],u['fin']])
        assert all(C[k]==v for k,v in q['carrier'].items() if k!='endpointVerdict')
        d=t['data'];M=section_model(d)
        (degree,n,K,domain,_),_,meta=M
        lo,hi=domain
        assert degree==3 and n==4 and not d['rational'] and K==(lo,)*4+(hi,)*4 and d['dim']==3
        ord_k,kc=expand(d['knots'],d['mults'])
        assert ord_k==K and len(set(kc))==2
        I,J=kc[0],kc[-1]
        values=bits(d['c']); assert len(values)==12
        control=[tuple(rounding(w)[:2] for w in values[i:i+3]) for i in (0,3,6,9)]
        B0=vector_differences(control,(Q(0),)*4+(Q(1),)*4,3)
        B1=vector_differences(B0,(Q(0),)*3+(Q(1),)*3,2)
        assert len(B0)==3 and len(B1)==2
        D=[rounding(w)[:2] for w in bits(t['direction'])]
        off=rounding(bits(C['offsetWord'])[0])[:2]
        if C['basisSense']=='-':off=neg(off)
        g=s['uv']
        g1,_=logical_axis(dict(g,degree=g['d'],nVerts=g['n'],mults=g['mult']))
        assert g1 is not None
        g2=dict(g,knots=g1['knots'],mult=g1['mults'])
        sh,V=curve(g2)
        for i,param in enumerate(s['par']):
            p0,=F(param); a,v=V(p0); z=(a-lo)/(hi-lo); h=1-z
            prev=prior[u['edge'],i]
            assert prev['frame']==r['expanded'] and prev['regular']
            actual,count=curve_boxes(g2,sh,param)
            assert all(x<=y<=z for (x,z),y in zip(actual,(a,v)))
            T=bounded_ratio(difference(actual[0],I),difference(J,I))
            assert T[0]<=z<=T[1]
            W=[h**3,3*h*h*z,3*h*z*z,z**3]
            D1=[-3*h*h,3*h*h-6*h*z,6*h*z-3*z*z,3*z*z]
            X,Y=coord_jet(W,D1,[tuple(x)+(pt(Q(1)),) for x in control])
            delta=difference(T,pt(z))
            X2=with_parameter_change(X,component_hull(B0),delta)
            Y2=with_parameter_change(Y,component_hull(B1),delta)
            R=inspect_model(X2,Y2,actual[1],D,off)
            targets=dict(ownTrimCell=[rounding(w)[:2] for w in bits(s['trim'][i])],
                         ownFinPoint=list(map(pt,F(s['fin'][i]))),
                         ownFinCells=[rounding(w)[:2] for w in bits(s['fin'][i])])
            out.append(dict(frame=r['expanded'],edge=u['edge'],end=i,possiblePcurveSpans=count,regular=R is not None,
                            outcomes={k:separation(R,t) for k,t in targets.items()} if R else {}))
assert len(out)==4 and not expected
print(json.dumps(sorted(out,key=lambda r:(r['edge'],r['end'])),sort_keys=True,separators=(',',':')))
