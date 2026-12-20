"""Select zero-word component tails, before reading native geometry."""
import base64
from bisect import bisect_right
from collections import Counter, defaultdict
import hashlib
import json
import math
from pathlib import Path
import struct
import sys
from xml.etree import ElementTree as ET
import zlib

S=Path(sys.argv[1]).resolve()
mode=sys.argv[2]
sys.path[:0]=[str(S/f'EXP{n}') for n in (203,266,268,567)]
from feature_nodes import candidates, features_tag
from short_reference_prefixes import body_width, component, short
from standalone_topology_prefixes import PAIR, prefix
from topology_naming_rows import naming

def unpack(text,packed):
    b=base64.b64decode(text)
    if not packed:
        return b
    assert b.startswith(bytes.fromhex('231dd571da8148a2a85898b21b89ef99'))
    p=16; blocks=[]
    while p+8<=len(b):
        n,k=struct.unpack_from('<II',b,p)
        p+=8
        if not n and not k:
            assert p==len(b)
            return b''.join(blocks)
        assert n>0 and k>0 and p+k<=len(b)
        v=zlib.decompress(b[p:p+k])
        assert len(v)==n
        blocks.append(v);p+=k
    assert False, 'no packed Keywords terminator'

import gzip
local_spline={(h,i,a):(sketch,slot,tail,z) for h,i,sketch,slot,tail,a,z,*_ in
              json.load(gzip.open(S/'EXP202/ranges.json.gz'))}
scope=defaultdict(list)
for r in json.load(open(sys.argv[3]))['rows']:
    scope[r['h'],r['i']].append(r)
attrs={(r['h'],r['i'],r['a']):r['attributes'] for r in json.load(open(sys.argv[4]))['rows']}
links=json.load(open(S/'EXP1188/original-wire-component-checks.json'))['rows']
counts=Counter()
out=[]
def declaration(name):
    x=name.encode('ascii')
    return struct.pack('<3H',65535,1,len(x))+x
def triplet(b,p):
    h,v,n=struct.unpack_from('<3d',b,p)
    return all(math.isfinite(y) for y in (h,v,n)) and 0<h<1 and 0<v<1 and 1<n<1000 and h/v==n
def frame(b,z):
    return b[z:z+10]==b'\x06'+bytes(9) and z+50<=len(b) and triplet(b,z+26)
for ln in sys.stdin:
    h,i,c,data,t,k=json.loads(ln)
    if (h,i) not in scope:continue
    b=base64.b64decode(data)
    xml=unpack(t,k)
    if not xml.startswith(b'<'):
        assert xml[0] in (133,134)
        xml=xml[1:]
    assert b'<!DOCTYPE' not in xml.upper()
    tags={(int(x.get('id')),x.get('Name')) for x in ET.fromstring(xml).iter() if x.get('id') and x.get('Name')}
    nodes=sorted((p,e,j) for p,e,j,n in candidates(b,features_tag(b)) if (j,n) in tags)
    begins=[p for p,e,j in nodes]
    for r in scope.pop((h,i)):
        a,z=r['a'],r['end']; width=z-a
        assert hashlib.sha256(b).hexdigest()==r['rf']
        assert b[a-1]==0 and struct.unpack_from('<I',b,a-5)[0]==width+1
        width_shift=sum(struct.unpack_from('<I',b,a-5+d)[0]==width+1 for d in (-2,-1,1,2))
        A=attrs.pop((h,i,a))
        count_mod=sum(x[2]=='LAST_BODY_MODIFYING_FEATURE_ID' for x in A)
        atom=[x[3] for x in A if x[0]=='BODY' and x[2]=='ATOM_ID_2001']
        edge=[x[3] for x in A if x[0]=='EDGE' and x[2]=='EDGE_ID_2001']
        counts.update({'wireFrames':1,'countedFrameShiftHits':width_shift,'lastModifierAttrs':count_mod,
                       'zeroAtom':sum(x==[0] for x in atom),'nonzeroAtom':sum(x!=[0] for x in atom)})
        j=bisect_right(begins,a)
        before=nodes[j-1] if j else None
        after=nodes[j] if j<len(nodes) else None
        row=dict(h=h,i=i,c=c,a=a,end=z,widthShiftHits=width_shift,atomZero=any(x==[0] for x in atom),
                 modifiers=count_mod,edgeIdentifierCount=len(edge))
        source=local_spline.get((h,i,a))
        if source is not None:
            sk,slot,tail,end=source
            assert before and after and before[1]<sk<tail<a<z<after[0]
            assert z==end and 0<a-tail<=64 and struct.unpack_from('<H',b,z+4)[0]==16
            row['localSpline']=[sk,slot,tail,before[2]]
            counts['countedSplineOwners']+=1
        if not frame(b,z):
            out.append(row); continue
        assert before and after and before[0]<before[1]<a<z<z+50<after[0]
        p,e,f=before
        d=declaration('moHelix_c')
        literal=b[p-len(d):p]==d
        assert literal or 0x8000<=struct.unpack_from('<H',b,p-2)[0]<0xffff
        assert r['curves'] and len(r['curves'])==1 and edge==[[1]]
        # Signed pitch and angles stay in the source fixture.
        shift=[x for x in (-4,-2,-1,1,2,4) if frame(b,z+x) or triplet(b,z+26+x)]
        name_shift=[x for x in (-4,-2,2,4) if b[p+x-len(d):p+x]==d]
        external=[]
        for q in links:
            if (q['file'],q['stream'],q.get('target'))!=(h[:8],i,f):continue
            t=q['targetAt']
            assert t>z and struct.unpack_from('<I',b,t)[0]==f
            assert struct.unpack_from('<3i',b,t+32)==(-12345,)*3
            assert struct.unpack_from('<d',b,q['unitAt'])[0]==1.
            external.append(t)
        counts.update({'helixTriplet':1,'literalDirectClass':literal,'shortUnassigned':not literal,
                       'typedTargetReference':len(external),'helixShiftHits':len(shift),'classShiftHits':len(name_shift)})
        row.update(dict(archiveNode=p,feature=f if literal else None,adjacentFeature=f,
                nameClassStart=p-len(d) if literal else None,helixWordsAt=z+26,
                afterNode=after[0],externalReferences=external,shiftedTriplet=shift,shiftedLiteral=name_shift,
                edgeOrdinalOne=True))
        out.append(row)
assert not scope and not attrs
print(json.dumps(dict(counts=counts,rows=sorted(out,key=lambda r:(r['h'],r['i'],r['a']))),
                 sort_keys=True,separators=(',',':')))
