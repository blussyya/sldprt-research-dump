import json,sys
from pathlib import Path
S=Path(sys.argv[1]); p=S/'EXP2130/check.py'
exec(compile(p.read_text().split('source=json.load(sys.stdin)',1)[0],str(p),'exec'),globals())
q,=json.load(sys.stdin)
assert q['status']=='boundedNativeRoster' and q['vertexless']
out=[]
for e in q.pop('edgeDetails'):
    G=e['ring']['words'];Q=words(G['centre']);A=words(G['normal']);X=words(G['x_axis'])
    R,=words(G['radius'])
    assert R>0
    statuses=[]
    for f in e['peers']:
        raw=f['surface'];typ=raw['type'];W=raw['words']
        O=words(W['centre' if typ=='TORUS' else 'pvec'])
        N=words(W['normal' if typ=='PLANE' else 'axis'])
        d=sub(Q,O);n2=dot(N,N)
        assert n2>0 and dot(A,A)>0
        data=dict(face=f['face'],fin=f['fin'],surface=raw['id'],kind=typ,
                  ringUnitFrame=dot(A,A)==dot(X,X)==1 and dot(A,X)==0,
                  peerAxisUnit=n2==1,normalParallel=not any(cross(A,N)))
        if typ=='PLANE':
            assert data['normalParallel']
            x=dot(d,N)
            data['sameSupport']=x==0
            data['orthogonalDistanceBinMetres']=to_bin(abs(x)) if n2==1 else None
        else:
            data['coaxial']=data['normalParallel'] and not any(cross(d,N))
            if data['coaxial'] and data['ringUnitFrame']:
                if typ=='CYLINDER':
                    r,=words(W['radius']);data['sameSupport']=r==R
                else:
                    M,=words(W['major_radius']);minor,=words(W['minor_radius'])
                    assert 0<M<minor
                    U=words(W['x_axis']);assert n2==dot(U,U)==1 and dot(U,N)==0
                    h2=dot(d,N)**2/n2
                    res=[(R-M)**2+h2-minor*minor,(R+M)**2+h2-minor*minor]
                    assert res[1]-res[0]==4*R*M and n2*dot(d,d)==dot(d,N)**2
                    F0=R*R+h2+M*M-minor*minor
                    quartic=F0*F0-4*R*R*M*M
                    assert quartic==res[0]*res[1] and quartic!=0
                    data.update(spindle=True,quarticSign=(quartic>0)-(quartic<0),branches=[dict(sign=(v>0)-(v<0),squaredMeridianResidualBinMetresSquared=to_bin(abs(v))) for v in res],
                                sameSupport=not all(res))
        statuses.append(data)
    out.append(dict(edge=e['edge'],circle=e['ring']['id'],actualUses=statuses))
q['edgesChecked']=out
print(json.dumps(q,sort_keys=True,separators=(',',':')))
