"""EXP-239. Check embedded plane poses in code-11000 annotation views."""
import gzip
import hashlib
import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{i}') for i in (226,234,237)]
from annotation_views import A, inputs, string, width, declare
from face_poses import dot, pose

COMP=declare('moCompRefPlane_c')
REF=declare('moRefPlane_c')
FACE=declare('moFaceRefPlnData_c')
I=(1.,0.,0.,0.,1.,0.,0.,0.,1.)


def main(root,maps,dest):
    visited=set()
    c=Counter()
    ranges=[]
    missing=[]
    other=[]
    max_error=0.
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        if d in visited or code!=11000:
            continue
        visited.add(d)
        for s in f['streams']:
            if s['type']!='Config-N':
                continue
            b,i=s['data'],s['id']
            a=b.find(A)
            if a<0:
                continue
            c['listsScanned']+=1
            count=struct.unpack_from('<H',b,a-2)[0]
            p=a+len(A)
            repeat=None
            for j in range(count):
                if j:
                    tag=struct.unpack_from('<H',b,p)[0]
                    if not (0x8000<=tag<0xffff and (repeat is None or repeat==tag)):
                        other.append([d[:8],i,j,p,tag])
                        break
                    repeat=tag
                    p+=2
                z,_=string(b,p)
                flag=b[z]
                assert flag in (0,1)
                q=z+1+72*flag
                matrix=struct.unpack_from('<9d',b,z+1) if flag else I
                view_vector=struct.unpack_from('<3d',b,q)
                view_id=struct.unpack_from('<I',b,q+85)[0]
                end=z+width(code)+72*flag
                cp=end+4
                if not b.startswith(COMP,cp):
                    p=end+32
                    continue
                c['componentDeclarations']+=1
                component=cp+len(COMP)
                tag,word=struct.unpack_from('<HI',b,component)
                assert 0x8000<=tag<0xffff and word==2
                owner=component+2+67+8
                if not b.startswith(REF,owner):
                    missing.append([d[:8],i,j,cp,'plane class not declared'])
                    break
                assert struct.unpack_from('<I',b,owner-8)[0]==0xffffffff
                assert b[owner+len(REF):owner+len(REF)+2]==bytes(2)
                data=owner+313
                if not b.startswith(FACE,data):
                    missing.append([d[:8],i,j,data,'plane data class not declared'])
                    break
                start=data+len(FACE)
                origin,normal,_,R,p,t,stop=pose(b,start)
                c['posesCompared']+=1
                err=math.dist(R[2::3],matrix[2::3])
                c['sameViewAxis']+=err<=1e-12
                c['sameViewMatrix']+=math.dist(R,matrix)<=1e-12
                c['sameViewVector']+=math.dist(t,view_vector)<=1e-12
                c['planeVectorFromOrigin']+=math.dist(t,tuple(-dot(origin,R[k::3]) for k in range(3)))<=1e-12
                max_error=max(max_error,err)
                ranges.append([d,i,j,view_id,cp,component,owner,data,start,p,stop])
                break
    raw=json.dumps(sorted(ranges),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(counts=c,missing=missing,otherTags=other,largestAxisError=max_error,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
