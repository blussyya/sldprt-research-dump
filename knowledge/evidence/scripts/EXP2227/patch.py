from pathlib import Path
import sys

source=Path(sys.argv[1]).read_text()
a=source.index('    for a,b,rec in zip(cuts,cuts[1:],old')
b=source.index("    exec(compile(Path(__file__).with_name('projection.inc')",a)
source=source[:a]+"""    def branch(t):
        j=0
        d,n,K,_,_=G[0][j]
        u=uv(t)[j]
        assert K[d]<=u<=K[n]
        return max(k for k in range(d,n) if K[k]<=u)
    rootOwners=[]
    for a,b,rec in zip(cuts,cuts[1:],old['pieces']):
        assert all(z['canonical'] and z['original'] and z['extended'] and not z['criticalOrEndTouches'] and not z['constantInternalKnot'] for z in rec)
        A,V=rec
        assert V['exactOneCell'] and not V['hits']
        roots=sorted((Q(l),Q(r),oid) for oid,n,rat,bracket in A['hits'] for l,r in bracket)
        if not roots:
            assert A['exactOneCell']
            C=fit(a,b);rawpieces.append((a,b,C,None));continue
        assert all(0<l<r<1 for l,r,_ in roots)
        assert all(y<z for (_,y,_),(z,_,_) in zip(roots,roots[1:]))
        ds,n,K,_,_=G[0][0]
        QK=sorted(set(K[ds:n+1]))
        B=[(a+(b-a)*l,a+(b-a)*r,QK[o]) for l,r,o in roots]
        L=[(a,B[0][0])]+[(x[1],y[0]) for x,y in zip(B,B[1:])]+[(B[-1][1],b)]
        C=[fit(l,r) for l,r in L]
        for (l,r),c in zip(L,C):rawpieces.append((l,r,c,None))
        for q,(l,r,z) in enumerate(B):
            a0,a1=L[q];b0,b1=L[q+1]
            assert a1==l and b0==r
            h0,h1=branch((a0+a1)/2),branch((b0+b1)/2)
            assert abs(h0-h1)==K.count(z) and K[max(h0,h1)]==z and 1<=K.count(z)<=ds
            assert (uv(l)[0]-z)*(uv(r)[0]-z)<0 and K.count(z)<=ds
            rawpieces.extend(((l,r,extend(C[q],Q(1),(r-a0)/(a1-a0)),h0),
                              (l,r,extend(C[q+1],(l-b0)/(b1-b0),Q(0)),h1)))
            rootOwners.append((l,r,h0,h1))
            overlap+=1
    assert overlap==25 and len(rootOwners)==25
"""+source[b:]
source=source.replace("assert len(guarded)==1 and len(guarded[0])==2 and len(set(guarded[0]))==2 and None not in guarded[0]", "assert len(guarded)==25 and all(len(v)==2 and len(set(v))==2 and None not in v for v in guarded)")
source=source.replace("assert all(v==[None] or v is guarded[0] for v in grouped.values())", "assert all(v==[None] or v in guarded for v in grouped.values())")
source=source.replace("monotonePieces=counts,total=total,refused='not uniformly chord-monotone'", "monotonePieces=counts,total=total,unprovedPeerPieces=[i for i,(a,b,C,k) in enumerate(BP) if not progress_positive(C,D)],refused='not uniformly chord-monotone'")
source=source.replace("    ub=Q(out['upperDistancePicometreCeiling'],10**12)+shift\n    out['unitScaledChartAlsoBelowEdgeWord']=ub<D0\n    out['unitScaledUpperDistancePicometreCeiling']=-((-ub*10**12).numerator//(-ub*10**12).denominator)", """    if out['allIntervalsBelowEdgeWord']:
        ub=Q(out['upperDistancePicometreCeiling'],10**12)+shift
        out['unitScaledChartAlsoBelowEdgeWord']=ub<D0
        out['unitScaledUpperDistancePicometreCeiling']=-((-ub*10**12).numerator//(-ub*10**12).denominator)
    out['rootBrackets']=overlap""")
source=source.replace("    if out['allIntervalsBelowEdgeWord']:","    if out['allIntervalsBelowEdgeWord']:",1)
source=source.replace('assert len(ans)==3','assert len(ans)==1')
mark="    out['rootBrackets']=overlap"
assert source.count(mark)==1
source=source.replace(mark,mark+"\n    if out['failedPointAt']:\n        B=Q(out['failedPointAt']['lowerDistancePicometres'],10**12)-shift\n        out['unitScaledSameProgressLowerPicometres']=(B*10**12).numerator//(B*10**12).denominator\n        assert Q(out['unitScaledSameProgressLowerPicometres'],10**12)>D0\n    exec(compile(Path(__file__).with_name('directed.inc').read_text(),'directed.inc','exec'),globals())")
source=source.replace('coversEachWholeTraceUsingItsOwnEndpointLevels','coversBothWholeTracesByContinuousNormalizedParameters')
print(source,end='')
