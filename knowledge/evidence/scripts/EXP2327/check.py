from pathlib import Path
import sys
S=Path(sys.argv[1])
p=S/'EXP2310/check.py'
s=p.read_text()
exec(compile(s.split('\nout=[]\n',1)[0],str(p),'exec'),globals())

def sum_boxes(a):
    result=pt(Q(0))
    for x in a:
        result=add(result,x)
    return result

def div(a,b):
    assert b[0]>0
    return mul(a,(1/b[1],1/b[0]))

def coord_jet(basis,ds,P):
    X=[sum_boxes(mul(pt(a),p[i]) for a,p in zip(basis,P)) for i in range(4)]
    Y=[sum_boxes(mul(pt(a),p[i]) for a,p in zip(ds,P)) for i in range(4)]
    pos=[div(v,X[3]) for v in X[:3]]
    deriv=[div(add(d,neg(mul(x,Y[3]))),X[3]) for d,x in zip(Y,pos)]
    return pos,deriv

def joint_enclosure(X,V,v,D,off):
    N=[add(mul(V[j],D[k]),neg(mul(V[k],D[j]))) for j,k in [(1,2),(2,0),(0,1)]]
    Z=[sq(x) for x in N]
    lo,hi=sqrt_bounds(sum(x[0] for x in Z))[0],sqrt_bounds(sum(x[1] for x in Z))[1]
    assert 0<lo<hi
    return [add(add(x,mul(pt(v),d)),mul(mul(off,n),(1/hi,1/lo))) for x,d,n in zip(X,D,N)]

def contains(B,A):
    return all(b<=a<=z<=y for (b,y),(a,z) in zip(B,A))

def cache_read(f):
    return json.loads((S/f).read_bytes())

prior={r['edge']:r for r in cache_read('EXP2310/proof.json')}
out=[]
for f in json.load(sys.stdin):
    for u in f['uses']:
        k=(f['h'],u.get('edge'))
        if k not in expected:continue
        old=expected.pop(k);s=u['input'];swept=s['swept'];C=u['carrier'];prev=prior[u['edge']]
        assert (old['frame'],old['fin'],old['face'])==(f['expanded'],u['fin'],u['face'])
        assert (prev['frame'],prev['fin'],prev['face'])==(f['expanded'],u['fin'],u['face'])
        assert u['pointIds']==points[f['h'],u['edge'],u['fin']]
        assert all(C[k]==v for k,v in old['carrier'].items() if k!='endpointVerdict')
        D0=list(map(pt,F(swept['direction'])))
        Dc=[rounding(w)[:2] for w in bits(swept['direction'])]
        t=swept['data']
        M=section_model(t)
        (degree,n,K,domain,_),P,meta=M
        lo,hi=domain
        assert meta==prev['sectionShape'] and degree==3 and n==4 and K==(lo,)*4+(hi,)*4
        w=bits(t['c'])
        dim=t['dim']
        assert dim in (3,4) and len(w)==4*dim
        Pc=[tuple(rounding(raw)[:2] for raw in w[i:i+dim])+(() if dim==4 else (pt(Q(1)),))
            for i in range(0,len(w),dim)]
        P0=[tuple(map(pt,q)) for q in P]
        assert all(contains(a,b) for a,b in zip(Pc,P0))
        g=s['uv']
        q,shape=logical_axis(dict(g,degree=g['d'],nVerts=g['n'],mults=g['mult']))
        assert shape==prev['pcurveShape'] and not g['rational']
        A,V=curve(dict(g,knots=q['knots'],mult=q['mults']))
        T=[F(x)[0] for x in s['par']]
        assert A[3][0]<=min(T)<max(T)<=A[3][1]
        raw_off,=bits(C['offsetWord'])
        off,=F(C['offsetWord'])
        sc={'+':1,'-':-1}[C['basisSense']]
        O0=pt(sc*off)
        Oc=rounding(raw_off)[:2]
        if sc<0:Oc=neg(Oc)
        assert Oc[0]<=O0[0]<=Oc[1]
        for i,p0 in enumerate(T):
            a,v=V(p0)
            t=(a-lo)/(hi-lo)
            b=1-t
            assert 0<=t<=1
            B=[b**3,3*b*b*t,3*b*t*t,t**3]
            d=[-3*b*b,3*b*b-6*b*t,6*b*t-3*t*t,3*t*t]
            d=[x/(hi-lo) for x in d]
            assert sum(B)==1 and sum(d)==0
            X0,U0=coord_jet(B,d,P0)
            J,m=jet(M,a)
            assert m==1 and J is not None and tuple(map(pt,J[0]))==tuple(X0) and tuple(map(pt,J[1]))==tuple(U0)
            Xc,Uc=coord_jet(B,d,Pc)
            assert contains(Xc,X0) and contains(Uc,U0)
            trim=[rounding(w)[:2] for w in bits(s['trim'][i])]
            fin=list(map(pt,F(s['fin'][i])))
            finCells=[rounding(w)[:2] for w in bits(s['fin'][i])]
            tests={}
            for key,X,U,D,O in [('directionOnly',X0,U0,Dc,O0),
                                ('directionAndOffset',X0,U0,Dc,Oc),
                                ('directionAndSectionControls',Xc,Uc,Dc,O0),
                                ('allThree',Xc,Uc,Dc,Oc)]:
                R=joint_enclosure(X,U,v,D,O)
                tests[key]=(R,dict(ownTrimCell=separation(R,trim),ownFinPoint=separation(R,fin),ownFinCells=separation(R,finCells)))
            assert all(tests['directionOnly'][1][z]==prev['sweepCellEnclosures'][i][z] for z in ('ownTrimCell','ownFinPoint'))
            assert all(contains(tests[key][0],tests['directionOnly'][0]) for key in tests)
            assert all(contains(tests['allThree'][0],x[0]) for x in tests.values())
            out.append(dict(edge=u['edge'],end=i,frame=f['expanded'],rational=dim==4,
                            outcomes={k:z[1] for k,z in tests.items()}))
assert not expected and len(out)==4
print(json.dumps(sorted(out,key=lambda r:(r['edge'],r['end'])),sort_keys=True,separators=(',',':')))
