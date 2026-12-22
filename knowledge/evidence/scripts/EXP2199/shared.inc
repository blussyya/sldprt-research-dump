from hashlib import sha256


def cell_projection(N,B):
    lo=tuple(l if n>=0 else h for n,(l,h) in zip(N,B));hi=tuple(h if n>=0 else l for n,(l,h) in zip(N,B))
    return dot(N,lo),dot(N,hi),lo,hi


def bounded_linear(A,b,bounds):
    lo,w=tuple(p[0] for p in bounds),tuple(y-x for x,y in bounds)
    assert all(v>0 for v in w)
    M=[[u*v for u,v in zip(a,w)] for a in A];B=[v-dot(a,lo) for a,v in zip(A,b)]
    norm=[max([abs(y),*[abs(x) for x in a]]) for a,y in zip(M,B)]
    assert all(n>0 for n in norm)
    M=[[v/n for v in a] for a,n in zip(M,norm)];B=[v/n for v,n in zip(B,norm)]
    n=len(bounds);m=len(B);d=2*n+m
    sign=[-1 if b<0 else 1 for b in B]
    # One artificial variable per equality; original coordinates and upper-bound slacks have zero cost.
    Z=[[v*k for v in a]+[Q(0)]*n+[Q(i==j) for j in range(m)] for i,(a,k) in enumerate(zip(M,sign))]
    for j in range(n):Z.append([Q(i==j) for i in range(n)]*2+[Q(0)]*m)
    R=[abs(v) for v in B]+[Q(1)]*n
    C=[0]*(2*n)+[1]*m
    V=list(range(2*n,2*n+m))+list(range(n,2*n))
    H=[[Q(i==j) for j in range(m+n)] for i in range(m+n)]
    for turn in range(10000):
        W=[C[v] for v in V]
        j=next((j for j in range(d) if sum(w*q[j] for w,q in zip(W,Z))>C[j]),None)
        if j is None:break
        valid=[i for i,p in enumerate(Z) if p[j]>0];assert valid
        i=min(valid,key=lambda i:(R[i]/Z[i][j],V[i]));q=Z[i][j]
        Z[i]=[x/q for x in Z[i]];R[i]/=q;H[i]=[h/q for h in H[i]];V[i]=j
        for k in range(len(Z)):
            b0=Z[k][j]
            if k==i or not b0:continue
            Z[k]=[x-b0*y for x,y in zip(Z[k],Z[i])];R[k]-=b0*R[i]
            H[k]=[x-b0*y for x,y in zip(H[k],H[i])]
        assert all(r>=0 for r in R)
    else:raise AssertionError('exact phase-I iteration budget reached')
    phase=dot([C[v] for v in V],R)
    if phase>0:
        W=[C[v] for v in V];Q0=[sum(w*a[j] for w,a in zip(W,H)) for j in range(m+n)]
        y=[v*k for v,k in zip(Q0[:m],sign)]
        ax=[dot(y,[a[j] for a in M]) for j in range(n)]
        assert all(q<=0 for q in Q0[m:])
        assert all(a+q<=0 for a,q in zip(ax,Q0[m:]))
        assert dot(y,B)+sum(Q0[m:])==phase
        gap=dot(y,B)-sum(max(Q(0),t) for t in ax)
        assert gap>0
        proof=sha256(json.dumps([str(x) for x in y],separators=(',',':')).encode()).hexdigest()
        return None,dict(verifiedFarkasSeparatingVector=True,nonzeroTerms=sum(bool(x) for x in y),redactedDigest=proof,_dual=[r/n for r,n in zip(y,norm)])
    assert phase==0
    x=[Q(0)]*n
    for v,r in zip(V,R):
        if v<n:x[v]=r
    assert all(0<=u<=1 for u in x) and all(dot(a,x)==v for a,v in zip(M,B))
    R=[p+q*t for p,q,t in zip(lo,w,x)]
    assert all(dot(a,R)==v for a,v in zip(A,b))
    return R,None


def in_cell(x,interior):
    lo,hi=box(x)
    if not interior:return lo,hi
    d=(hi-lo)/2**(1200 if interior=='deepSigned' else 50 if interior=='narrowSigned' else 20) if interior!='closedSigned' else Q(0)
    if x==0 and interior!='interiorUnsigned':
        negative=struct.pack('>d',x)[0]==128
        return (lo+d,Q(0)) if negative else (Q(0),hi-d)
    return lo+d,hi-d


def shared_origins(rows,interior=False):
    by_sources=defaultdict(list)
    for (h,i),r in rows.items():by_sources[h].extend(r.values())
    out=[]
    for h,uses in sorted(by_sources.items()):
        pts={};pls={}
        for q in uses:
            for ids,k in [(pts,'point'),(pls,'plane')]:
                data=q['P'] if k=='point' else (q['O'],q['N']);j=q[k]
                if j in ids:assert ids[j]==data
                else:ids[j]=data
        pkeys=sorted(pts);skeys=sorted(pls);pn={j:3*k for k,j in enumerate(pkeys)};sn={j:3*len(pkeys)+k for k,j in enumerate(skeys)}
        PP={j:[tuple(map(Q,read(pts[j]))),tuple(in_cell(v,interior) for v in read(pts[j]))] for j in pkeys}
        NN={j:[tuple(map(Q,read(pls[j][0]))),tuple(map(Q,read(pls[j][1]))),tuple(in_cell(v,interior) for v in read(pls[j][0]))] for j in skeys}
        bb=[]
        for j in pkeys:
            P,B=PP[j];bb.extend(rsub(v,(x,x)) for x,v in zip(P,B))
        for j in skeys:
            O,N,B=NN[j];l,u,_,_=cell_projection(N,[rsub(v,(x,x)) for x,v in zip(O,B)]);bb.append((l,u))
        A=[];b=[]
        for p in uses:
            i,j=p['point'],p['plane'];P,B=PP[i];O,N,OBox=NN[j];offset=pn[i]
            a=[Q(0)]*len(bb);a[offset:offset+3]=N;a[sn[j]]=-1
            A.append(a);b.append(dot(N,[o-v for o,v in zip(O,P)]))
        x,certificate=bounded_linear(A,b,bb)
        if x:
            X={j:tuple(v+d for v,d in zip(PP[j][0],x[pn[j]:pn[j]+3])) for j in pkeys}
            O1={}
            for j in skeys:
                O,N,B=NN[j];r=x[sn[j]]+dot(N,O);l,u,p,q=cell_projection(N,B);t=(r-l)/(u-l)
                assert 0<=t<=1
                O1[j]=tuple((1-t)*a+t*b for a,b in zip(p,q))
            assert all(dot(NN[r['plane']][1],[v-z for v,z in zip(X[r['point']],O1[r['plane']])])==0 for r in uses)
            assert all(a<=v<=b for j in pkeys for v,(a,b) in zip(X[j],PP[j][1]))
            assert all(a<=v<=b for j in skeys for v,(a,b) in zip(O1[j],NN[j][2]))
            if interior in ('interiorSigned','narrowSigned','deepSigned'):
                def exact_round(t,v):
                    if t==0:return v==0
                    return struct.pack('>d',float(t))==struct.pack('>d',v)
                assert all(exact_round(v,o) for j in pkeys for v,o in zip(X[j],read(pts[j])))
                assert all(exact_round(v,o) for j in skeys for v,o in zip(O1[j],read(pls[j][0])))
            D=sha256(json.dumps([[[str(t) for t in X[j]] for j in pkeys],[[str(t) for t in O1[j]] for j in skeys]],separators=(',',':')).encode()).hexdigest()
            status=dict(fixedNormalsSharedOriginsFeasible=True,witnessDigest=D)
        else:
            lam=certificate.pop('_dual')
            status=dict(fixedNormalsSharedOriginsFeasible=False,**certificate)
            if interior in ('interiorSigned','narrowSigned','deepSigned'):
                B0=[];openEnds=[]
                def allowed(v):
                    bits=struct.unpack('>Q',struct.pack('>d',v))[0]
                    return (bits&1)==0
                for i in pkeys:
                    src=read(pts[i]);P=PP[i][0]
                    B0.extend(rsub(in_cell(v,'closedSigned'),(x,x)) for v,x in zip(src,P))
                    openEnds.extend([(not allowed(v),not allowed(v)) for v in src])
                for j in skeys:
                    src=read(pls[j][0]);O,N,_=NN[j]
                    T=[rsub(in_cell(v,'closedSigned'),(o,o)) for v,o in zip(src,O)]
                    l,u,_,_=cell_projection(N,T);B0.append((l,u))
                    strict=any(n and not allowed(v) for n,v in zip(N,src));openEnds.append((strict,strict))
                values=[dot(lam,[z[k] for z in A]) for k in range(len(B0))]
                gap=dot(lam,b)-sum(max(u*l,u*h) for u,(l,h) in zip(values,B0))
                assert gap<=0
                forced=[k for k,(v,O0) in enumerate(zip(values,openEnds)) if v and O0[1 if v>0 else 0]]
                keys=[]
                for k in forced if gap==0 else []:
                    direction='upper' if values[k]>0 else 'lower'
                    if k<3*len(pkeys):
                        point=pkeys[k//3];axis=k%3
                        keys.append(['POINT.pvec',point,axis,direction])
                    else:
                        j=skeys[k-3*len(pkeys)];N=NN[j][1];O=read(pls[j][0]);
                        for axis,(n,o) in enumerate(zip(N,O)):
                            if n and not allowed(o):
                                high=(n>0)==(values[k]>0)
                                keys.append(['PLANE.pvec',j,axis,'upper' if high else 'lower'])
                status['closedSignedGapSign']=(gap>0)-(gap<0)
                status['forbiddenForcedMidpoints']=keys
                status['strictTiesEvenExcludedAtFixedNormals']=gap==0 and bool(forced)
        out.append(dict(h=h,points=len(pkeys),planes=len(skeys),equalities=len(A),variables=len(bb),**status))
    return out
