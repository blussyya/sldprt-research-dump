"""EXP-930. Read counted variable fillet sections across the original and independent parts."""
from collections import Counter
from pathlib import Path
import bisect
import json
import math
import re
import struct
import sys

P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P/'EXP195'))
from parameters import inputs,candidates,features_tag,short

TAG=b'\xff\xff\x01\x00\x0b\x00VarFillet_c'
VERT_DIM=b'\xff\xff\x01\x00\x0b\x00moVertDim_c'
EDGE_DIM=b'\xff\xff\x01\x00\x0b\x00moEdgeDim_c'
COMP=b'\xff\xff\x01\x00\x0e\x00moCompVertex_c'


def measure(root,maps):
    out=[]
    total=0
    for f in inputs(root,maps):
        total+=1
        code=f['version']
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures' or TAG not in s['data']:
                continue
            b=s['data']
            tag=features_tag(b)
            F=list(candidates(b,tag))
            starts=[q[0]for q in F]
            scalars=list(short(b,tag,code))
            for m in re.finditer(re.escape(TAG),b):
                a=m.end()
                j=bisect.bisect_left(starts,a)
                if j>=len(F)or F[j][0]!=a:
                    continue
                z=starts[j+1]if j+1<len(F)else len(b)
                edge=b.index(EDGE_DIM,a,z)
                vert=b.index(VERT_DIM,edge,z)
                eclass,n=struct.unpack_from('<HH',b,edge-4)
                vclass,k=struct.unpack_from('<HH',b,vert-4)
                assert 0x8000<=eclass<0xffff and eclass==vclass and k==2*n
                dims=[]
                for p,q,t,name in scalars:
                    if not vert<p<z:
                        continue
                    assert name=='D0' if not dims else name==f'D0{len(dims)}'
                    shift=4 if 7000<=code<10000 else 0
                    w=t+shift
                    r=struct.unpack_from('<d',b,w)[0]
                    assert math.isfinite(r) and 0<=r<1.
                    centre_offset=29 if code<=9000 else 31
                    x=w+centre_offset
                    first,second=b[x:x+24],b[x+24:x+48]
                    assert first==second
                    C=struct.unpack('<3d',first)
                    assert all(math.isfinite(v) and abs(v)<1000 for v in C)
                    dims.append(dict(name=name,valueAt=w,centreAt=x,radius=r,centre=C))
                assert len(dims)==k
                comp=b.find(COMP,vert,z)
                atom=None
                if comp>=0:
                    start=comp+len(COMP)+2
                    value,copy=struct.unpack_from('<II',b,start+7)
                    if value==copy and value>0 and struct.unpack_from('<H',b,start)[0]==2:
                        atom=value
                out.append(dict(file=f['sha'],stream=s['id'],save=code,feature=F[j][2],scope=[a,z],
                                edgeListWithCount=[edge-4,n],vertexListWithCount=[vert-4,k],firstLiteralAtom=atom,
                                sections=dims))
    return dict(parts=total,records=sorted(out,key=lambda v:(v['file'],v['stream'],v['scope'][0])))


if __name__=='__main__':
    print(json.dumps(measure(*map(Path,sys.argv[1:]))))
