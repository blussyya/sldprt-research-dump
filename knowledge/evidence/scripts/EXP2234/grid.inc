def box(K,l,r):
    raw=[]
    for a,b,C,k in K:
        x,y=max(a,l),min(b,r)
        if x>y:continue
        Z=restrict(C,(x-a)/(b-a),(y-a)/(b-a))
        assert all(z[3]>0 for z in Z)
        raw.extend(tuple(v/z[3] for v in z[:3]) for z in Z)
    assert raw
    return tuple((min(z),max(z)) for z in zip(*raw))

def corridor(p0,p1,q0,q1,N):
    assert p0<p1 and q0<=q1
    t=[Q(i,N) for i in range(N+1)]
    px=[p0+i*(p1-p0) for i in t];qx=[q0+i*(q1-q0) for i in t]
    PP0=[box(PP,a,b) for a,b in zip(px,px[1:])]
    BP0=[box(BP,a,b) for a,b in zip(qx,qx[1:])]
    domain=(D0-shift)**2
    prev={};allclear=0
    for i,X in enumerate(PP0):
        now={}
        for j,Y in enumerate(BP0):
            u=sum(max((a-d)**2,(b-c)**2) for (a,b),(c,d) in zip(X,Y))
            if u>=domain:continue
            allclear+=1
            if i==j==0:
                now[j]=u
                continue
            possible=[k for k in (now.get(j-1),prev.get(j),prev.get(j-1)) if k is not None]
            if possible:now[j]=max(u,min(possible))
        prev=now
        if not prev and i>0:
            return dict(grid=N,provedClearCells=allclear,provedCorridor=False,firstEmptyRow=i)
    final=prev.get(N-1)
    if final is None:
        return dict(grid=N,provedClearCells=allclear,provedCorridor=False,firstEmptyRow=None)
    bound=Q(isqrt(final.numerator*10**24//final.denominator)+1,10**12)+shift
    b=bound*10**12
    return dict(grid=N,provedClearCells=allclear,provedCorridor=True,
                unitScaledUpperPicometreCeiling=-((-b).numerator//b.denominator))

runs=[]
for i,rec in enumerate(recorded):
    if rec[-1]:continue
    # Include verified guard pieces on each side if available.
    a,b=max(0,i-2),min(len(recorded)-1,i+2)
    if runs and a<=runs[-1][1]+1:
        runs[-1][1]=b
    else:runs.append([a,b])
assert len(recorded)==out['checkPieces'] and sum(not x[-1] for x in recorded)==out['unprovedPieces']
fits=[]
for a,b in runs:
    p0,q0=recorded[a][0],recorded[a][1];p1,q1=recorded[b][2],recorded[b][3]
    assert all(x[2:4]==y[:2] for x,y in zip(recorded[a:b],recorded[a+1:b+1]))
    choices=[]
    if p0<p1 and q0<=q1:
        for N in [8,16,32,64]:
            V=corridor(p0,p1,q0,q1,N)
            choices.append(V)
            if V['provedCorridor']:break
    fits.append(dict(oldSplitRangeStart=a,oldSplitRangeEnd=b,planeBounds=[str(p0),str(p1)],
                     peerBounds=[str(q0),str(q1)],attempts=choices))
out['localRectangularCorridors']=fits
out['wholeReplacementCertifiedBothCharts']=bool(fits) and all(q['attempts'] and q['attempts'][-1]['provedCorridor'] for q in fits)
