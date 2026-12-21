import json,sys
from pathlib import Path
S=Path(sys.argv[1]); p=S/'EXP2130/check.py'
exec(compile(p.read_text().split('source=json.load(sys.stdin)',1)[0],str(p),'exec'),globals())
q,=json.load(sys.stdin)
assert q['status']=='boundedNativeRoster' and q['vertexless']
out=[]
plane84=[]
for e in q.pop('edgeDetails'):
    G=e['ring']['words'];Q=words(G['centre']);A=words(G['normal']);X=words(G['x_axis'])
    R,=words(G['radius'])
    assert R>0
    statuses=[]
    for f in e['peers']:
        raw=f['surface'];typ=raw['type'];W=raw['words']
        O=words(W['pvec'])
        N=words(W['normal' if typ=='PLANE' else 'axis'])
        d=sub(Q,O);n2=dot(N,N)
        assert n2>0 and dot(A,A)>0
        data=dict(face=f['face'],faceSavedNodeID=f['faceSavedNodeID'],fin=f['fin'],surface=raw['id'],kind=typ,
                  ringUnitFrame=dot(A,A)==dot(X,X)==1 and dot(A,X)==0,
                  peerAxisUnit=n2==1,normalParallel=not any(cross(A,N)))
        if typ=='PLANE':
            assert data['normalParallel']
            x=dot(d,N)
            data['sameSupport']=x==0
            data['orthogonalDistanceBinMetres']=to_bin(abs(x)) if n2==1 else None
        else:
            data['coaxial']=data['normalParallel'] and not any(cross(d,N))
            assert typ=='CYLINDER' and data['coaxial'] and data['ringUnitFrame'] and n2==1
            r,=words(W['radius']);data['sameSupport']=r==R
        if typ=='PLANE' and raw['id']==84:
            assert e['edge'] in (10,54) and n2==1
            plane84.append((e['edge'],Q,O,N,dot(d,N)))
        statuses.append(data)
    out.append(dict(edge=e['edge'],circle=e['ring']['id'],actualUses=statuses))
a,b=sorted(plane84)
assert a[0]==10 and b[0]==54 and a[2:4]==b[2:4]
assert not b[4] and a[4] and dot(sub(a[1],b[1]),a[3])==a[4]
assert sum(not x['sameSupport'] for E in out for x in E['actualUses'])==1
q['plane84RingSeparationMetres']=str(abs(a[4]))
q['edgesChecked']=out
print(json.dumps(q,sort_keys=True,separators=(',',':')))
