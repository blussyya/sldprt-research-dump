"""Select literal face-name bodies with a short feature link."""
from collections import Counter
import json
from pathlib import Path
import re
import struct
import sys

B=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(B/f'EXP{n}')for n in (183,203)]
from arrays import inputs
from feature_nodes import xml

T={'moFromSktEnt3IntSurfIdRep_c','moEndFace3IntSurfIdRep_c','moFromSktEntSurfIdRep_c',
   'moEndFaceSurfIdRep_c','moFilletSurfIdRep_c','moSimpleSurfIdRep_c',
   'moSurfaceIdRep_c','moThreeIntSurfIdRep_c'}
BODY=re.compile(rb'\xff\xff\x01\x00(..)([A-Za-z_][A-Za-z_0-9]{3,64}_c)',re.S)


def main(root,maps):
    O=[];C=Counter();seen=set()
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if h in seen:continue
        seen.add(h)
        K=next((s for s in f['streams']if s['type']in ('KeyWords','KeyWords__ZLB')),None)
        if K is None:continue
        known={int(x.get('id'))for x in xml(K)if x.get('id')and x.get('Name')}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':continue
            b=s['data']
            for m in BODY.finditer(b):
                n=m[2].decode()
                if n not in T or struct.unpack('<H',m[1])[0]!=len(m[2]):
                    continue
                q=m.end()
                C[n+':literal']+=1
                if q+30>len(b):continue
                ctx,fr,doc,owner,stamp=struct.unpack_from('<3H2I',b,q)
                if ctx or not 0x8000<=fr<0xffff or not 0<doc<40000 or owner not in known or not stamp:
                    continue
                C[n+':candidate']+=1
                W=[list(struct.unpack_from('<3i',b,q+14+shift))for shift in (-4,-2,0,2,4)]
                O.append(dict(file=h,code=c,stream=s['id'],className=n,at=m.start(),body=q,
                              keyAt=q+14,owner=owner,stamp=stamp,doc=doc,fr=fr,words=W))
    print(json.dumps(dict(counts=C,rows=sorted(O,key=lambda r:(r['file'],r['stream'],r['at']))),indent=1))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
