from hashlib import sha256
import json,sys
from pathlib import Path

p=Path(sys.argv[1]).read_bytes()
assert sha256(p).hexdigest()=='ae5f644728787aa6fc3d9c58548f2129f4b0fb190122f749302566ee4b8935ca'
R=[]
occupied=set()
for f in json.loads(p):
    for r in f.get('rows',()):
        if r['state']!='strict nonperiodic sentinel tail':continue
        assert all(r['controlsRejected'])
        k,a,b=r['knots'];m,u,v=r['multiplicities']
        d,n=r['declared'],r['physical']
        assert k!=m and b-a==8*n and v-u==2*n and d<n
        for j in range(d,n):
            K=[k,a+8*j,a+8*j+8]
            M=[m,u+2*j,u+2*j+2]
            for _,x,y in (K,M):
                for q in range(x,y):
                    t=(f['h'],f['config'],0,f['digest'],q)
                    assert t not in occupied
                    occupied.add(t)
            R.append(dict(h=f['h'],numericConfig=f['config'],firstOrdinaryPartition=0,
                          expandedSHA256=f['digest'],streamSHA256=f['streamDigest'],byteOrder='big',
                          surface=r['surface'],nurbs=r['nurbs'],axis=r['axis'],physicalPairIndex=j,
                          KNOT_SET=K,KNOT_MULT=M))
assert len(R)==89 and len(occupied)==890
print(json.dumps(R,sort_keys=True,separators=(',',':')))
