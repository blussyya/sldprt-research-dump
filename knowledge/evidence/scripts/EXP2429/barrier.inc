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

answer=[]
for name,K,actual,key,targetKey,direction in [
    ('planeToPeer',BP,actual_plane,'planeFraction','peerFraction','peerPointToWholePlane'),
    ('peerToPlane',PP,on_actual_peer,'peerFraction','planeFraction','planePointToWholePeer')]:
    sample={Q(i,32) for i in range(33)}
    for v in prior['directedProbesFromAlternativeMap']:
        sample.add(Q(v[key]))
        if v['direction']==direction:
            sample.add(Q(v['testedActualTargetFraction']))
    first=Q(0);steps=[];failure=None
    for t in sorted(sample):
        H=actual(t);assert H[3]>0
        point=tuple(c/H[3] for c in H[:3])
        ranges,forbidden,held=restrict_for_point(K,point)
        if t in (0,1):
            ranges=[(t,t)] if any(a<=t<=b for a,b in ranges) else []
        nextFirst=next((max(a,first) for a,b in ranges if b>=first),None)
        steps.append(dict(source=str(t),outerTargetIntervals=[[str(a),str(b)] for a,b in ranges],
                          strictlyForbiddenPolynomials=forbidden,unresolvedLeaves=held,
                          leastNecessaryMonotoneTarget=str(nextFirst) if nextFirst is not None else None))
        if nextFirst is None:
            failure='directed no target enclosure' if not ranges else 'ordered outer sets cannot be traversed'
            break
        first=nextFirst
    answer.append(dict(direction=name,testCount=len(sample),steps=steps,barrier=failure))
out['necessaryFreeSpaceBarrier']=answer
out['approach']='whole opposite finite interval, signed exact Bernstein outer feasibility slices'
