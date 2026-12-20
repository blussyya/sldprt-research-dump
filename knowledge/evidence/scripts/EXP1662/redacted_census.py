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

def typ(b,p):
    return 0<=p and p+2<=len(b) and 0x8000<=struct.unpack_from('<H',b,p)[0]<0xffff

def rigid(b,p):
    from math import fsum
    if p<0 or p+104>len(b):return False
    v=struct.unpack_from('<13d',b,p)
    if not all(math.isfinite(x) for x in v) or v[-1]!=1.:return False
    rows=[v[i:i+3] for i in (0,3,6)]
    dot=lambda x,y:fsum(a*b for a,b in zip(x,y))
    det=dot(rows[0],tuple(rows[1][(i+1)%3]*rows[2][(i+2)%3]-rows[1][(i+2)%3]*rows[2][(i+1)%3] for i in range(3)))
    return max(abs(dot(x,y)-(i==j)) for i,x in enumerate(rows) for j,y in enumerate(rows))<=1e-12 and abs(det-1)<=1e-12

scope=defaultdict(list)
if mode=='original':
    for g in json.load(open(sys.argv[3])):
        if (g['k'],g['pre'],g['post'])==('Config-N-ResolvedFeatures','parameterDisplayTail.emptyCString','feature.name'):
            for h,i,c,a,z in g['rows']:scope[h,i].append((a,z))
counts=Counter(); found=[];moves=[]
move={(r["file"],r["stream"],r["owner"]):r["distance"] for r in json.load(open(S/"EXP889/checked-modern-moves.json"))}
empty=bytes.fromhex('fffeff00'); F=bytes((255,))*4
for ln in sys.stdin:
    h,i,c,data,t,k=json.loads(ln)
    if mode=='original' and (h,i) not in scope:continue
    b=base64.b64decode(data)
    try:
        xml=unpack(t,k)
        if not xml.startswith(b'<'):
            assert xml[0] in (133,134)
            xml=xml[1:]
        assert b'<!DOCTYPE' not in xml.upper()
        tags={(int(x.get('id')),x.get('Name')) for x in ET.fromstring(xml).iter() if x.get('id') and x.get('Name')}
        nodes={p:j for p,_,j,n in candidates(b,features_tag(b)) if (j,n) in tags}
    except (AssertionError,ValueError,IndexError,struct.error,ET.ParseError,zlib.error):
        assert mode!='original'
        counts['unreadableIndex']+=1
        continue
    counts['streams']+=1
    counts['indexedNodes']+=len(nodes)
    candidates_=scope.pop((h,i),()) if mode=='original' else ((z-w,z) for z in nodes for w in (162,170,194,273))
    for a,z in candidates_:
        w=z-a
        if mode=='original':
            counts['originalGaps']+=1
            counts['originalBytes']+=w
        if a<4 or b[a-4:a]!=empty or z not in nodes or not typ(b,z-2):continue
        counts['guardedWidth'+str(w)]+=1
        if w==316 and mode=='original':
            before=max((p for p in nodes if p<a),default=-1)
            owner=nodes.get(before)
            checked=move.get((h,i,owner))
            if checked is not None:
                saved=struct.unpack_from('<d',b,a+288)[0]
                moves.append([h,i,c,a+288,owner,saved==checked,abs(saved-checked)])
        if w==273:
            shape=b[a:a+4]==F and b[a+4:a+8]==bytes(4) and b[a+8:a+12]==bytes((8,0,0,0))
            q=[p for p in (a+22,a+128) if rigid(b,p)]
            if shape and len(q)==2:
                shifted=sum(rigid(b,p+d) for p in q for d in [-4,-2,2,4])
                same=b[q[0]:q[0]+104]==b[q[1]:q[1]+104]
                counts['doubleFrame']+=1
                counts['frameShiftHits']+=shifted
                found.append([h,i,c,a,z,nodes[z],'twoRota',q,shifted,same])
        elif w in (162,170,194):
            p=a+{162:124,170:130,194:158}[w]
            val=b[z-14:z-6]==struct.pack('<d',1e-5)
            if not typ(b,p) or not val or b[z-6:z-2]!=bytes(4):
                counts['shortWidthRefused'+str(w)]+=1
                continue
            counts['shortWidth'+str(w)]+=1
            prior=b.rfind(struct.pack('<3H',65535,1,15)+b'moFromEndSpec_c',0,p)
            counts['precedingFromEndLiteral'+str(w)]+=prior>=0
assert not scope
print(json.dumps(dict(counts=counts,frames=sorted(found),moveDisplacementControls=sorted(moves)),sort_keys=True,separators=(',',':')))
