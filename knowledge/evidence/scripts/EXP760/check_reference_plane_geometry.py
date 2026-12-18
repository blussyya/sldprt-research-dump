from collections import Counter, defaultdict
import json
import math
import struct
import sys
from pathlib import Path

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}') for n in (183,203,225)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml
from placements import planes

W=defaultdict(list)
for r in json.loads(Path(__file__).with_name('original-reference-plane-offsets.json').read_text()):
    W[r[0],r[1]].append(r)
C=Counter()
O=[]
F=[]
I=(1.,0.,0.,0.,1.,0.,0.,0.,1.)
marker=bytes((255,255,1,0,14,0))+b'moRefPlnData_c'
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
    d,c=f['sha'][:8],f['version']
    if not any(r[0]==d for r in W):
        continue
    S={s['name']:s for s in f['streams']}
    k=next(s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB'))
    names={(int(n.get('id')),n.get('Name')) for n in xml(k) if n.get('id') and n.get('Name')}
    for s in f['streams']:
        i,b=s['id'],s['data']
        checks=W.pop((d,i),())
        if not checks:
            continue
        C['streams']+=1
        lw=S[s['name'].replace('-ResolvedFeatures','-LWDATA')]
        poses=planes(lw,c)
        known=sorted((p,id0) for p,_,id0,name in candidates(b,features_tag(b)) if (id0,name) in names)
        tag0=None
        for r in checks:
            _,_,code,a,p,fid,flag,end,index=r
            assert code==c==11000
            matches=[(x,j) for x,j in known if x<a]
            node,owner=matches[-1]
            assert owner==fid
            literal=b[a:p]==marker
            if literal:
                assert p-a==len(marker) and tag0 is None
                tag0=index-1
            else:
                assert p-a==2 and struct.unpack_from('<H',b,a)[0]==0x8000|tag0
            def geometry(pos):
                o=struct.unpack_from('<3d',b,pos)
                n=struct.unpack_from('<3d',b,pos+24)
                f=b[pos+48]
                if f not in (0,1):
                    return None
                pos+=49
                rot=struct.unpack_from('<9d',b,pos) if f else I
                pos+=72*f
                trans=struct.unpack_from('<3d',b,pos)
                return o,n,rot,trans
            q=geometry(p)
            assert q and b[p+48]==flag
            assert all(math.dist(x,y)<=1e-12 for x,y in zip(q,poses[fid]))
            assert abs(math.hypot(*q[1])-1)<=1e-12
            z=p+49+72*flag
            assert z+24+66==end
            for offset in (-2,2):
                extra=geometry(p+offset)
                C['shiftedGeometryMatches']+=bool(extra and all(math.dist(x,y)<=1e-12 for x,y in zip(extra,poses[fid])))
            fields=[(a,p,'literalClass' if literal else 'shortClass'),(p,p+24,'origin'),
                    (p+24,p+48,'normal'),(p+48,p+49,'rotationFlag')]
            if flag:
                fields.append((p+49,z,'rotation'))
            fields.extend(((z,z+24,'translation'),(z+24,end,'unknownTail')))
            F.extend([d,i,x,y,'referencePlane.'+label] for x,y,label in fields)
            C['poses']+=1
            C['literalClass']+=int(literal)
            C['shortClass']+=int(not literal)
            C['storedRotations']+=flag
            C['bitwiseOriginAndNormal']+=struct.pack('<6d',*q[0],*q[1])==struct.pack('<6d',*poses[fid][0],*poses[fid][1])
            O.append([d,i,c,fid,node,a,p,flag,z,end,tag0])
assert not W
print(json.dumps(dict(counts=C,rows=sorted(O),fields=sorted(F)),indent=2,sort_keys=True))
