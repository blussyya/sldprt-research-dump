"""EXP-854. Check the five cached sketch bodies and their surrounding frame copies."""
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
import zlib

BASE=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(BASE/'EXP837'))
from read_versioned_split_selections import inputs,candidates,features_tag,xml

D='300d7f07'
G=bytes.fromhex('231dd571da8148a2a85898b21b89ef99')


def main():
    root,maps=map(Path,sys.argv[1:])
    f=next(f for f in inputs(root,maps) if f['sha'][:8]==D)
    s=f['streams'][8];b=s['data']
    assert f['version']==12000 and s['type']=='Config-N-ResolvedFeatures'
    k=next(q for q in f['streams'] if q['type'] in ('KeyWords','KeyWords__ZLB'))
    N={(int(x.get('id')),x.get('Name')):x.get('Type') for x in xml(k) if x.get('id') and x.get('Name')}
    F=[(a,z,j,N[j,t]) for a,z,j,t in candidates(b,features_tag(b)) if (j,t) in N]
    packages=[]
    for a,owner in [(55155,111),(109590,172),(111088,172),(135993,958),(137555,958)]:
        n,g,u,v=struct.unpack_from('<I16sII',b,a)
        assert n==v+32 and g==G
        x=zlib.decompressobj()
        zz=a+28+v
        raw=x.decompress(b[a+28:zz],u+1)
        assert x.eof and not x.unused_data and len(raw)==u and raw.startswith(b'PS')
        top=max(q for q in F if q[0]<a)
        assert top[2:]==(owner,'Sketch')
        packages.append(dict(start=a,end=zz,owner=owner,expanded=u,sha=hashlib.sha256(raw).hexdigest()))
    assert packages[1]['expanded']==packages[3]['expanded']==1925
    assert packages[1]['end']-packages[1]['start']==packages[3]['end']-packages[3]['start']==1068
    assert packages[1]['sha']!=packages[3]['sha']
    copies=[];fields=[]
    for a,z in [(108024,134448),(108132,134556),(108621,135045),(108729,135153),(109299,135702),(109407,135810)]:
        assert b[a-1]==b[z-1]==1
        assert b[a:a+104]==b[z:z+104]
        R=struct.unpack_from('<9d',b,a)
        assert all(abs(sum(R[k*3+i]*R[k*3+j] for k in range(3))-(i==j))<1e-12
                   for i in range(3) for j in range(3))
        assert all(math.isfinite(q) for q in struct.unpack_from('<3d',b,a+72))
        assert struct.unpack_from('<d',b,a+96)==(1.,)
        copies.append([a,z])
        fields.extend([D,8,p,p+72,'cachedSketch.repeatedRotation'] for p in (a,z))
        fields.extend([D,8,p+72,p+96,'cachedSketch.repeatedVector'] for p in (a,z))
    print(json.dumps(dict(file=f['sha'],save=f['version'],stream=8,packages=packages,frameCopies=copies,
                          fields=sorted(fields)),separators=(',',':'),sort_keys=True))


if __name__=='__main__':
    main()
