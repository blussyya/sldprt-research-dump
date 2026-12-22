prior,=json.loads(Path(__file__).with_name('e2226-proof.json').read_text())
assert prior['edge']==row['edge'] and prior['frame']==row['frame']
T=(D0+shift)**2

def restrict_for_point(K,x):
    stack=[]; initialExclusions=0
    for a,b,C,_ in K:
        W=[h[3] for h in C];assert all(w>0 for w in W)
        hull=[(min(h[j]/w for h,w in zip(C,W,strict=True)),max(h[j]/w for h,w in zip(C,W,strict=True))) for j in range(3)]
        if sum(max(a-v,v-b,0)**2 for v,(a,b) in zip(x,hull,strict=True))>T:
            initialExclusions+=1
            continue
        V=[[h[j]-x[j]*h[3] for h in C] for j in range(3)]
        A=[sum(z)-T*w for z,w in zip(zip(*(product(v,v) for v in V)),product(W,W),strict=True)]
        stack.append((a,b,tuple((v,) for v in A),0))
    kept=[];removed=initialExclusions;budget=0
    while stack:
        a,b,C,k=stack.pop()
        v=[h[0] for h in C]
        if min(v)>0:
            removed+=1
        elif max(v)<=0 or k==8:
            kept.append((a,b));budget+=k==8 and max(v)>0
        else:
            l,r=split(C);m=(a+b)/2
            stack.extend(((a,m,l,k+1),(m,b,r,k+1)))
    merged=[]
    for a,b in sorted(kept):
        if merged and a<=merged[-1][1]:
            merged[-1]=(merged[-1][0],max(merged[-1][1],b))
        else:merged.append((a,b))
    return merged,removed,budget

def peak_screen():
    from numpy import array,linspace,unique
    from scipy.spatial import cKDTree
    from scipy.optimize import minimize_scalar

    # Floating calculations only nominate rational parameters for exact checking.
    def sampled(P):
        x,y=[],[]
        for a,b,C,tag in P:
            if tag is not None:continue
            n=max(4,int(float(b-a)*16384))
            v=array(C,dtype=float); degree=len(v)-1
            a0,b0=float(a),float(b)
            for q in linspace(0,1,n+1):
                H=array([comb(degree,j)*q**j*(1-q)**(degree-j) for j in range(degree+1)])@v
                x.append(a0+(b0-a0)*q);y.append(H[:3]/H[3])
        return array(x),array(y)

    def objective_pieces(P):
        return [(float(a),float(b),array(C,dtype=float)) for a,b,C,tag in P if tag is None]

    def closest_screen(point,ts,gaps,idx,K):
        a,b=ts[max(0,idx-2)],ts[min(len(ts)-1,idx+2)]
        best=(float(gaps),ts[idx])
        for u,v,C in K:
            l,h=max(a,u),min(b,v)
            if not l<h:continue
            d=len(C)-1
            def obj(t):
                q=(t-u)/(v-u)
                z=array([comb(d,j)*q**j*(1-q)**(d-j) for j in range(d+1)])@C
                y=z[:3]/z[3]-point
                return float(y@y)
            cand=minimize_scalar(obj,bounds=(l,h),method='bounded',options={'xatol':1e-15})
            best=min(best,(cand.fun,cand.x),(obj(l),l),(obj(h),h))
        return best

    anchor=[(Q(x['planeFraction']),Q(x['peerFraction'])) for x in prior['directedProbesFromAlternativeMap']]
    ans=[]
    for label,A,B,funA,funB,j in [('planeToPeer',PP,BP,actual_plane,on_actual_peer,0),('peerToPlane',BP,PP,on_actual_peer,actual_plane,1)]:
        screenSource,SP=sampled(A);T0,TP=sampled(B)
        ds,ids=cKDTree(TP).query(SP,k=1)
        cand=[(float(ds[i]),i) for i in range(1,len(ds)-1) if ds[i]>=ds[i-1] and ds[i]>=ds[i+1]]
        picked=[]
        skip={q[j] for q in anchor}
        for _,i in sorted(cand,reverse=True):
            t=Q(round(float(screenSource[i])*2**44),2**44)
            if not 0<t<1 or t in skip or any(abs(t-k)<Q(1,4096) for k,_ in picked):continue
            picked.append((t,i))
            if len(picked)==24:break
        K=objective_pieces(B)
        rows=[]
        threshold=(D0-shift)**2
        for t,i in picked:
            H=funA(t);u=tuple(x/H[3] for x in H[:3])
            _,r=closest_screen(SP[i],T0,ds[i]**2,ids[i],K)
            q=Q(round(float(r)*2**48),2**48)
            W=funB(q);v=tuple(x/W[3] for x in W[:3])
            D=d2(u,v)
            if D<threshold:
                upper=Q(isqrt(D.numerator*10**24//D.denominator)+1,10**12)+shift
                bound=upper*10**12; ceil=-((-bound.numerator)//bound.denominator)
                rows.append(dict(source=str(t),target=str(q),actualFiniteWitnessBelowWord=True,upperPicometres=ceil))
            else:
                ranges,forbidden,held=restrict_for_point(B,u)
                rows.append(dict(source=str(t),target=str(q),actualFiniteWitnessBelowWord=False,
                    strictWholeTargetExclusion=not ranges,outerTargetIntervals=[[str(a),str(b)] for a,b in ranges],
                    strictlyForbiddenPieces=forbidden,unresolvedLeaves=held))
        ans.append(dict(direction=label,selectedPeakProbes=rows,sourceScreenCount=len(screenSource),targetScreenCount=len(T0)))
    return ans
out['directedPeakProbes']=peak_screen()
