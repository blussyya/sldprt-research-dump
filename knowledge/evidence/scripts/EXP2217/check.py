import json,sys,math
from pathlib import Path
s=Path(sys.argv[1]);p=s/'EXP2192/check.py'
exec(compile(p.read_text().split('exec(compile(Path(__file__)',1)[0],str(p),'exec'))
exec(compile((s/'EXP2192/curve_bound.inc').read_text(),'curve_bound.inc','exec'))
def prod(a,b):
    d,e=len(a)-1,len(b)-1
    return [sum(a[i]*b[k-i]*Q(comb(d,i)*comb(e,k-i),comb(d+e,k)) for i in range(max(0,k-e),min(d,k)+1)) for k in range(d+e+1)]
prior={q['edge']:q for q in json.loads(Path(__file__).with_name('e2197-proof.json').read_text())}
ans=[]; globals0=None
for row in json.load(sys.stdin):
    old=prior[row['edge']];assert row['frame']==old['frame']
    P0,=[f for f in row['sides'] if 'input' in f]
    S0,=[f for f in row['sides'] if 'peerInput' in f]
    h=S0['peerInput']; p0=P0['input'];assert old['peerFin']==S0['fin'] and old['peerSurface']==S0['surface']
    assert P0['points']==S0['points'][::-1] and P0['vertexWords']==S0['vertexWords'][::-1]
    assert not any(p0['flags']) and not h['uv']['periodic'] and not h['uv']['rational']
    ud,uv=curve(h['uv']);assert ud[0]==2
    ax,pv,(O,N,X,Y,J)=plane_inputs(p0)
    if X!=J:
        ans.append(dict(edge=row['edge'],withheld='raw affine chart does not already lie in literal plane'));continue
    shift=Q(0)
    U=F(p0['C'])
    for j,E in enumerate((X,Y)):
        z,w=sqrt_iv(inner(E,E));shift+=max(map(abs,U[j::2]))*max(abs(z-1),abs(w-1))
    lo,hi=[F(q)[0] for q in h['par']]
    lo0,hi0=[F(q)[0] for q in p0['p']]
    g,G=shape(h['grid']);assert g is None and not any(old['periodicSurface'])
    cuts=sorted({lo,hi,*[t for t in ud[2] if lo<t<hi]})
    assert len(cuts)-1==len(old['pieces']) and all(ud[2].count(t)<=2 for t in cuts[1:-1])
    pols=[];checks=[];overlap=0; rawpieces=[]
    def fit(a,b):
        n=2*sum(x[0] for x in G[0])
        B=bezier([hym(G,*uv(a+(b-a)*Q(j,n))) for j in range(n+1)])
        f=Q(1,7);assert exact_polynomial(B,f)==hym(G,*uv(a+(b-a)*f))
        return B
    def extend(B,a,b):
        n=len(B)-1
        return bezier([exact_polynomial(B,a+(b-a)*Q(j,n)) for j in range(n+1)])
    for a,b,rec in zip(cuts,cuts[1:],old['pieces']):
        assert all(z['canonical'] and z['original'] and z['extended'] and not z['criticalOrEndTouches'] and not z['constantInternalKnot'] for z in rec)
        roots=[(j,oid,Q(l),Q(r)) for j,z in enumerate(rec) for oid,n,rat,bracket in z['hits'] for l,r in bracket]
        if not roots:
            assert all(z['exactOneCell'] for z in rec)
            C=fit(a,b);rawpieces.append((a,b,C,None));continue
        (j,o,l,r),=roots
        assert 0<l<r<1
        ds,n,K,_,_=G[0][j]; z=sorted(set(K[ds:n+1]))[o]
        c,d=a+(b-a)*l,a+(b-a)*r
        assert (uv(c)[j]-z)*(uv(d)[j]-z)<0 and K.count(z)<=ds
        A,B=fit(a,c),fit(d,b)
        extA=extend(A,Q(1),(d-a)/(c-a));extB=extend(B,(c-d)/(b-d),Q(0))
        assert j==1
        def branch(t):
            uv1=uv(t)[j];return max(k for k in range(ds,n) if K[k]<=uv1)
        rawpieces += [(a,c,A,None),(d,b,B,None),(c,d,extA,branch((a+c)/2)),(c,d,extB,branch((d+b)/2))]
        overlap+=1
    assert overlap==1
    exec(compile(Path(__file__).with_name('projection.inc').read_text(),'projection.inc','exec'),globals())
    D=diff(F(p0['fin'][1]),F(p0['fin'][0]));DD=inner(D,D);assert DD>0
    D0=word(row['edgeWord'])
    T=sorted({lo0,hi0,*[v for v in ax[2] if lo0<v<hi0]})
    assert all(ax[2].count(v)<=ax[0] for v in T[1:-1])
    PF=[(v-lo0)/(hi0-lo0) for v in T]
    def actual_plane(t):
        u,v=pv(lo0+(hi0-lo0)*t)
        return (*(o+u*x+v*y for o,x,y in zip(O,X,Y)),Q(1))
    PC=controls_for(actual_plane,PF,ax[0])
    PP=[(a,b,C,None) for a,b,C in zip(PF,PF[1:],PC)]
    BP=sorted([((hi-b)/(hi-lo),(hi-a)/(hi-lo),C[::-1],k) for a,b,C,k in rawpieces],key=lambda q:(q[0],q[1],q[3] or 0))
    for trace in (PP,BP):
        intervals=sorted({(a,b) for a,b,C,branchKey in trace})
        assert intervals[0][0]==0 and intervals[-1][1]==1
        assert all(a<b for a,b in intervals)
        assert all(a==b for (_,a),(b,_) in zip(intervals,intervals[1:]))
    grouped={}
    for a,b,C,key in BP:grouped.setdefault((a,b),[]).append(key)
    guarded=[v for v in grouped.values() if len(v)>1]
    assert len(guarded)==1 and len(guarded[0])==2 and len(set(guarded[0]))==2 and None not in guarded[0]
    assert all(v==[None] or v is guarded[0] for v in grouped.values())
    counts=[sum(progress_positive(C,D) for a,b,C,k in Z) for Z in (PP,BP)]
    total=list(map(len,(PP,BP)))
    if counts!=total:
        ans.append(dict(edge=row['edge'],monotonePieces=counts,total=total,refused='not uniformly chord-monotone'));continue
    def slots(t): return [0,branch(t)]
    k=Path(__file__).with_name('kernel.inc')
    exec(compile(k.read_text(),str(k),'exec'),globals())
    ub=Q(out['upperDistancePicometreCeiling'],10**12)+shift
    out['unitScaledChartAlsoBelowEdgeWord']=ub<D0
    out['unitScaledUpperDistancePicometreCeiling']=-((-ub*10**12).numerator//(-ub*10**12).denominator)
    out['rawEdgeWordBinary64']=row['edgeWord'][2]
    out['endpointProjectionLevelsSame']=[x==y for x,y in zip(F0,F1)]
    out['coversEachWholeTraceUsingItsOwnEndpointLevels']=True
    out['bothPeerCellCandidatesCoverRootBracket']=True
    out['actualFinIDs']=[P0['fin'],S0['fin']]
    ans.append(out)
assert len(ans)==3
print(json.dumps(ans,sort_keys=True))
