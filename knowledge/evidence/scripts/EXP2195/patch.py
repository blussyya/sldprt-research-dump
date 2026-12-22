from pathlib import Path
import sys
p=Path(sys.argv[1]);s=p.read_text()
s=s.replace("assert guard=='periodicAxis' and plain is None","assert guard is None and plain is not None")
s=s.replace('    split=','    peerKnots=').replace(' t in split]',' t in peerKnots]').replace('len(split)-1','len(peerKnots)-1')
a="result=[]\n";assert s.count(a)==1;s=s.replace(a,"exec(compile(Path(__file__).with_name('projection.inc').read_text(), 'projection.inc', 'exec'))\nexec(compile(Path(__file__).with_name('unit-lift.inc').read_text(), 'unit-lift.inc', 'exec'))\n\n"+a)
a="    bounds=whole_affine_pair(a,b,G,bp,bs,up,us,O,N,X,Y,J,tEdge)\n    result.append(x|{'comparison':out,'fullAffinePairBounds':bounds})"
b="    assert not any(p0['flags']) and not q0['uv']['periodic'] and not q0['uv']['rational']\n    f=full_progress_pair(a,b,G,bp,bs,up,us,O,N,X,Y,J,V[::-1],tEdge)\n    W=[word(z) for z in p['vertexWords']]\n    planeEnds=[]\n    for h0,P0,w0 in zip(bp,V[::-1],W):\n        u0,v0=up(h0); P1=tuple(o+u0*j+v0*y for o,j,y in zip(O,J,Y))\n        gap=d2(P1,P0); planeEnds.append({'equalsOwnVertex':gap==0,'vsOwnVertexWord':cmp(gap,w0*w0),'distanceBinMetres':floorbin(gap) if gap else None})\n    lift=normalized_lift(p0,X,Y,J,N,up,bp,V[::-1],W,f,tEdge)\n    result.append(x|{'normalizedFrameSamePairing':lift,'projectedPlaneEndpointChecks':planeEnds,'projectionPairing':f,'literalPlaneFrame':{'ownXPerpendicular':inner(N,X)==0,'ownXUnit':inner(X,X)==1,'ownNormalUnit':inner(N,N)==1}})";assert s.count(a)==1;s=s.replace(a,b)
print(s,end='')
