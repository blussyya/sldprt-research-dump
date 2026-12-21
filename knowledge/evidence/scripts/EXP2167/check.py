import json,sys
from pathlib import Path
from collections import Counter
S=Path(sys.argv[1]);p=S/'EXP2137/check.py'
exec(compile(p.read_text().split('prior=json.loads',1)[0],str(p),'exec'),globals())
sources=json.load(sys.stdin)
prior=json.load(open(sys.argv[2]))
old={(r['h'],r['body'],r['edge'],r['fin'],r['trim']):r for r in
    json.load(open(S/'EXP1792/proof.json'))['rows'] if r['kind']=='CYLINDER'}
assert len(old)==20
def sgn(v):return (v>0)-(v<0)
def predicate(P,G,kind):
    O=words(G['pvec'])
    if kind=='PLANE':
        N=words(G['normal']);assert any(N)
        v=dot(sub(P,O),N)
        return dict(sign=sgn(v),squaredOrthogonalDistanceLog2BinMetresSquared=to_bin(v*v/dot(N,N)))
    assert kind=='CYLINDER'
    N=words(G['axis']);X=words(G['x_axis'])
    R,=words(G['radius']);assert R>0 and dot(N,N)>0
    rho=standard_cyl(P,O,N,R)[0]/dot(N,N)
    assert rho==dot(sub(P,O),sub(P,O))-dot(sub(P,O),N)**2/dot(N,N)-R*R
    aff=raw_affine(P,O,raw_affine_rows(N,X),R)[0]
    return dict(axisLineSign=sgn(rho),literalAffineSign=sgn(aff),
        axisLineSquaredRadialResidualLog2BinMetresSquared=to_bin(abs(rho)),
        literalAffineSquaredRadialResidualLog2BinMetresSquared=to_bin(abs(aff)))
out=[]
for a,b in zip(sources,prior,strict=True):
 for f in a['finsWithAlternative']:
    aa=f[-1];D=aa.pop('analyticPayload')
    if not D or D['kind']!='CYLINDER':continue
    k=a['h'],a['body'],*f[:3]
    v=old.pop(k); assert v['support']==D['surface']
    E=D['cylinderExtra'];typ=E['peer'][1]
    record=dict(h=a['h'],code=a['code'],config=a['config'],body=a['body'],edge=f[0],fin=f[1],trim=f[2],
                support=D['surface'],faces=E['faces'],peer=E['peer'],vertexIds=E['vertexIds'],ends={})
    G=D['words'];N=words(G['axis']);X=words(G['x_axis'])
    record.update(normalUnit=dot(N,N)==1,referenceUnit=dot(X,X)==1,orthogonal=dot(N,X)==0)
    for variant in ('sourceFIN','sourceTrim'):
        z=[]
        for i,pt in enumerate(D[variant]):
            if pt is None:z.append(None);continue
            P=words(pt);own=predicate(P,G,'CYLINDER')
            assert own['literalAffineSign']==v['obs'][variant][i]['literalFrameSigns'][0]
            peer=predicate(P,E['peerWords'],typ) if E['peerWords'] else None
            z.append(dict(own=own,peer=peer))
        record['ends'][variant]=z
    out.append(record)
 assert a==b
assert not old
print(json.dumps(out,sort_keys=True,separators=(',',':')))
