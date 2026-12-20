def factor(s,uv,o,n):
    axes,ctrl=s
    U,V=axes
    p,m,k,original,extended=U
    d,l,h,voriginal,vextended=V
    assert (d,l,len(h))==(1,2,4)
    a,b=h[1:3]
    assert a<b and h==(a,a,b,b) or a<b and list(h)==[a,a,b,b]
    saved=uv[1]
    assert saved in (a,b)
    assert all(c[3]>0 for c in ctrl)
    border=0 if saved==a else 1
    assert len(ctrl)==m*l
    z=dot(o,n)
    T=[tuple(dot(c[:3],n)-c[3]*z for c in ctrl[j*l:(j+1)*l]) for j in range(m)]
    assert all(not c[border] for c in T)
    other=b if border==0 else a
    qc=tuple(c[1-border]/(other-saved) for c in T)
    un=(k[p],k[m])
    vn=(a,b)
    uc=(max(un[0],original[0],extended[0]),min(un[1],original[1],extended[1]))
    vc=(max(a,voriginal[0],vextended[0]),min(b,voriginal[1],vextended[1]))
    assert uc[0]<uc[1] and vc[0]<vc[1] and saved in vc
    uu=(p,m,k,un,un)
    vv=(d,l,h,vn,vn)
    whole=((uu,vv),ctrl)
    def q(u):
        i,w=ns['boor_coeff'](uu,u)
        assert (i,w)==ns['independent_basis'](uu,u) and sum(w)==1 and all(x>=0 for x in w)
        return sum(co*x for co,x in zip(qc[i:i+len(w)],w))
    def check(u,v):
        i,w=ns['independent_basis'](uu,u)
        j,t=ns['independent_basis'](vv,v)
        assert j==0 and t==((b-v)/(b-a),(v-a)/(b-a)) or j==0 and list(t)==[(b-v)/(b-a),(v-a)/(b-a)]
        den=sum(x*y*ctrl[(i+k)*l+e][3] for k,x in enumerate(w) for e,y in enumerate(t))
        assert den>0
        point=ns['direct_homogeneous'](whole,u,v)
        assert (dot(point,n)-z)*den==(v-saved)*q(u)
    out=[]
    for label,u,v in [('native',un,vn),('commonTyped',uc,vc)]:
        cells=[];ends=set()
        for i in range(p,m):
            lo,hi=max(u[0],k[i]),min(u[1],k[i+1])
            if lo>=hi:continue
            ends.update([lo,hi])
            c=coefficients(q,p,lo,hi)
            actual=[sign(q(lo)),sign(q(hi))]
            for t in (lo+(hi-lo)*Q(2,7),lo+(hi-lo)*Q(4,7)):
                for r in (v[0],(v[0]+v[1])/2,v[1]):
                    check(t,r)
            roots=roots_open_unit(power(c))
            cells.append({'span':i,'bernsteinSigns':list(map(sign,c)),'oneSidedSigns':[sign(c[0]),sign(c[-1])],
                          'literalBoundarySigns':actual,'openRoots':roots})
        end_signs=[sign(q(x)) for x in sorted(ends)]
        assert cells
        for t in sorted(ends):
            for r in (v[0],(v[0]+v[1])/2,v[1]):
                check(t,r)
        out.append({'domain':label,'cells':cells,'boundarySigns':end_signs,
                    'zeroBoundaryOrdinals':[i for i,x in enumerate(end_signs) if not x],
                    'exhaustiveConstantV':all(x['openRoots']==0 for x in cells) and all(end_signs),
                    'independentExactEvaluationChecks':6*len(cells)+3*len(ends)})
    return {'VDegree':d,'VCoefficientCount':l,'VClampedSingleCell':True,'savedVBoundary':['lower','upper'][border],
            'positiveWeightControlCount':len(ctrl),'VBoundaryZeroCoefficientCount':len(T),
            'QControlSigns':list(map(sign,qc)),'domains':out}
