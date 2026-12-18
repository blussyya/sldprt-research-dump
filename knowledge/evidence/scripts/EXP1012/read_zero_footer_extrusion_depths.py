"""Read counted extrusion depth nodes before four empty display footers."""
from collections import defaultdict
import json
import lzma
from pathlib import Path
import struct
import sys

P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{n}')for n in (183,195,203)]
from arrays import inputs
from feature_nodes import candidates,features_tag
from parameters import short

root,maps,source=map(Path,sys.argv[1:])
W=defaultdict(list)
for r in json.loads(lzma.decompress(source.read_bytes()))['rows']:
    if r.get('projectedFieldZero') and r.get('lastZero'):
        W[r['file'],r['stream']].append(r)

result=[]
T=1e-9
for f in inputs(root,maps):
    for s in f['streams']:
        b=s['data']
        group=W.pop((f['sha'],s['id']),())
        if not group:
            continue
        feat=list(candidates(b,features_tag(b)))
        dims={p:(v,name)for p,_,v,name in short(b,features_tag(b),f['version'])}
        for r in group:
            q=r['at']
            p=q-318
            v,n=dims[p]
            assert n=='D1' and v==q-286
            owner=[(a,i,label)for a,_,i,label in feat if a<p][-1]
            value=struct.unpack_from('<d',b,v)[0]
            assert abs(value-r['projectedMetres'])<=T
            assert b[p-6:p-2]==struct.pack('<I',1)
            literal=b'ParallelPlaneDistanceDim_c'
            tag=struct.pack('<3H',0xffff,1,len(literal))+literal
            if b[p-6-len(tag):p-6]==tag:
                form='literal'
                assert owner[2]=='Base-Extrude'
            else:
                form=hex(struct.unpack_from('<H',b,p-8)[0])
                assert form=='0x80f2' and owner[2]=='Boss-Extrude1'
            assert struct.unpack_from('<2d',b,q+40)==(0.,-1.)
            assert struct.unpack_from('<d',b,q+274)[0]==struct.unpack_from('<d',b,q+298)[0]==0.
            control=sum(abs(struct.unpack_from('<d',b,v+j)[0]-value)<=T for j in (-2,2))
            result.append(dict(file=f['sha'],stream=s['id'],code=f['version'],at=q,sourceAt=owner[0],
                               owner=owner[1],name=owner[2],typedAt=v,typedDepthMetres=value,
                               projectedMetres=r['projectedMetres'],form=form,shiftControl=control))
assert not W and len(result)==4
print(json.dumps(sorted(result,key=lambda r:(r['file'],r['at'])),indent=1))
