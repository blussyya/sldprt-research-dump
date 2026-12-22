from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
s=s.replace("assert guard=='periodicAxis' and plain is None","assert guard is None and plain is not None")
s=s.replace('    assert b[0]==1 and not q0[\'uv\'][\'rational\']',"    assert b[0]==2 and not q0['uv']['rational'] and not q0['uv']['periodic'] and not any(p0['flags'])")
a=s.index('    split=sorted');z=s.index('    T,V=',a);s=s[:a]+s[z:]
a="    assert x['peerDomainEveryAffinePiece']\n    bounds=whole_affine_pair(a,b,G,bp,bs,up,us,O,N,X,Y,J,tEdge)\n    result.append(x|{'comparison':out,'fullAffinePairBounds':bounds})"
b="    W0=[word(z) for z in p['vertexWords']]\n    Q0=[F(z) for z in p0['fin']]\n    U0=[up(z) for z in bp]\n    planeEnds=[]\n    for (u,v),P0,T0 in zip(U0,Q0,W0):\n        raw=tuple(o+u*x+v*y for o,x,y in zip(O,X,Y)); delta=d2(raw,P0)\n        l,h=normalized_gap(u,v,O,J,Y,P0)\n        planeEnds.append({'literalAffineExact':not delta,'literalAffineVsOwnVertexWord':cmp(delta,T0*T0),'normalizedVsOwnVertexWord':cmp(h,T0*T0) if h<T0*T0 else cmp(l,T0*T0) if l>T0*T0 else 0})\n    result.append(x|{'comparison':out,'planeEndpoints':planeEnds,'literalPlaneFrame':{'xPerpendicular':inner(X,N)==0,'xUnit':inner(X,X)==1,'normalUnit':inner(N,N)==1}})"
assert s.count(a)==1;s=s.replace(a,b).replace('assert len(result)==2','assert len(result)==10').replace('for h in (0,Q(1,4),Q(1,2),Q(3,4),1):','for h in [Q(k,16) for k in range(17)]:')
print(s,end='')
