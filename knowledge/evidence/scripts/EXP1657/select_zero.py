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

known=defaultdict(list)
if mode=='original':
    for g in json.loads(Path(sys.argv[3]).read_text()):
        if g['k']!='Config-N-ResolvedFeatures' or g['post']!='topologyComponent.innerTag':
            continue
        if g['pre'] not in ('checkedCopiedName.nativeWord7','copiedNamingLink.savedSecond'):
            continue
        for h,i,c,a,z in g['rows']:
            if z-a>=14:
                known[h,i].append((a,z,g['pre']))
zero=[]
refused=[]
stats=Counter()
for ln in sys.stdin:
    h,i,c,data,text,packed=json.loads(ln)
    if mode=='original' and (h,i) not in known:
        continue
    b=base64.b64decode(data)
    W=body_width(c)
    try:
        xml=unpack(text,packed)
        if not xml.startswith(b'<'):
            assert xml[0] in (133,134)
            xml=xml[1:]
        assert b'<!DOCTYPE' not in xml.upper()
        tags={(int(x.get('id')),x.get('Name')):x.get('Type') or x.tag
              for x in ET.fromstring(xml).iter() if x.get('id') and x.get('Name')}
        nodes=[(a,j,tags[j,n]) for a,_,j,n in candidates(b,features_tag(b)) if (j,n) in tags]
    except (AssertionError,ValueError,IndexError,struct.error,ET.ParseError,zlib.error):
        stats['unreadableIndex']+=1
        continue
    A=[a for a,_,_ in nodes]
    if mode=='original':
        bounds=known[h,i]
    else:
        bounds=[]
        for m in PAIR.finditer(b):
            p=m.start()-20
            if p<0 or not prefix(b,p):
                continue
            x=component(b,p,W)
            if x is not None and x>=16:
                bounds.append((x-16,x-2,'independentScan'))
    chosen=set()
    for a,z,k in bounds:
        if z in chosen or not short(struct.unpack_from('<H',b,z-2)[0]):
            continue
        v,r=struct.unpack_from('<Id',b,z-14)
        if v!=0 or not math.isfinite(r) or not 1e-8<abs(r)<1:
            continue
        controls=[]
        for d in (4,2):
            p=z+d+W+3
            inside=p+54<=len(b)
            pref=inside and bool(prefix(b,p))
            comp=component(b,p,W) if pref else None
            controls.append([d,inside,pref,comp==z+d])
        hits=[z+d+W+3 for d,_,_,match in controls if match]
        if len(hits)!=1:
            refused.append([h,c,i,z,controls])
            continue
        p=hits[0]
        chosen.add(z)
        j=bisect_right(A,a)-1
        if j<0:
            continue
        fid,ty=nodes[j][1:]
        after=naming(b,p+38)
        left=naming(b,a-16) if k=='copiedNamingLink.savedSecond' and a>=16 else None
        zero.append(dict(h=h,i=i,c=c,a=a,z=z,at=z-10,prefix=p,
                         containing=fid,following=after[2] if after else -1,
                         left=left[2] if left else -1,type=ty,rightChecks=controls,sha=hashlib.sha256(b).hexdigest()))
print(json.dumps(dict(counts=stats,rightRefusals=sorted(refused),rows=sorted(zero,key=lambda r:(r['h'],r['i'],r['at']))),
                 sort_keys=True,separators=(',',':')))
