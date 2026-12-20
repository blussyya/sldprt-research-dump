"""Check the remaining appearance bytes against bounded source references."""
import base64
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import struct
import sys
import zlib

S=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(S/'EXP562'))
from naming_frames import LINK, anchor_links

meta=json.load(open(sys.argv[2]))
Q={r[0]:r for r in meta['items'] if r[4]=='VisualStates__ZLB'}
out=[]
proof=[]
proposal=[]
totals=Counter()

for line in sys.stdin:
    h,c,rr=json.loads(line)
    q=Q.pop(h)
    _,_,i,j,_,start,stop,_,chunks,n,gaps=q
    by_name={name:(idx,base64.b64decode(raw)) for idx,name,raw in rr}
    idx,packed=next(v for name,v in by_name.items() if name.split('/')[-1]=='VisualStates__ZLB')
    assert idx==i and stop<=len(packed)
    b=b''.join(zlib.decompress(packed[a+8:z]) for a,z,_,_ in chunks)
    assert len(b)==n
    refs={}
    for name,(idx,raw) in by_name.items():
        m=re.fullmatch(r'(?:Contents/)?Config-(\d+)(?:-ResolvedFeatures)?',name,re.I)
        if not m:continue
        # Require the previously checked archive name grammar. Restrict IDs to the search window.
        ids={struct.unpack_from('<I',b,p)[0] for a,z,*_ in gaps for p in range(a,z-7)}
        names,direct=anchor_links(raw,ids)
        refs[idx]=set(pair for group in names.values() for pair in group)
        refs[idx].update(LINK.unpack_from(raw,p)[2:] for p in direct)
    if h.startswith('e1f38af5'):
        common=struct.pack('<HHH',0xffff,1,len('moEndFaceSurfIdRep_c'))+b'moEndFaceSurfIdRep_c'
        source_idx,src=by_name['Config-0']
        i0,i1,j0,j1=2076,2120,6521,6565
        assert b[2094:2120]==src[6539:6565]==common
        assert b[i0:i1]==src[j0:j1]
        shifted=[d for d in (-4,-2,2,4) if b[i0:i1]==src[j0+d:j1+d]]
        assert not shifted
        pair=struct.unpack_from('<II',b,i0)
        matching_sources=sorted(k for k,v in refs.items() if pair in v)
        assert matching_sources and pair[0]==94
        assert matching_sources==[by_name["Config-0-ResolvedFeatures"][0]]
        assert any(a<=i0<2094<=z for a,z,*_ in gaps)
        proof.append([h,i,j,i0,i1,source_idx,j0,j1,matching_sources,shifted])
        proposal.extend([[h,i,j,2076,2080,'expandedVisual.featureId'],
                         [h,i,j,2080,2084,'expandedVisual.featureSavedSecond'],
                         [h,i,j,2084,2094,'expandedVisual.featureSuffixCopyUnknown']])
    for a,z,left,right in gaps:
        v=b[a:z]
        decl=[]
        for m in re.finditer(rb'\xff\xff\x01\x00',v):
            p=m.start()
            if p+6>len(v):continue
            size=struct.unpack_from('<H',v,p+4)[0]
            s=v[p+6:p+6+size]
            if len(s)==size and re.fullmatch(rb'[a-zA-Z][a-zA-Z0-9_]+',s):
                decl.append([a+p,a+p+6+size,s.decode()])
        matches=[]
        for p in range(a,z-7):
            pair=struct.unpack_from('<II',b,p)
            if pair[0] and pair[1]:
                matches.extend([p,si,pair[0]] for si,k in refs.items() if pair in k)
        totals['gaps']+=1
        totals['bytes']+=z-a
        totals['literalDeclarations']+=len(decl)
        totals['sourceFeaturePairs']+=len(matches)
        out.append([h,i,j,a,z,left,right,hashlib.sha256(v).hexdigest(),decl,matches])
assert not Q
print(json.dumps(dict(totals=totals,rows=sorted(out),copyProof=proof,proposed=proposal),sort_keys=True,separators=(',',':')))
