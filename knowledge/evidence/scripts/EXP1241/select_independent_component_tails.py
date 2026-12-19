"""Find archived scalar candidates before checked components in a held-out cohort."""
from bisect import bisect_right
from collections import Counter
from pathlib import Path
import json
import lzma
import math
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,203,266,268,567)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml
from short_reference_prefixes import body_width,component,short
from standalone_topology_prefixes import PAIR,prefix
from topology_naming_rows import naming


def main(root,maps,out):
    original=set(json.loads(lzma.decompress((BASE/'EXP186'/'atlas.json.xz').read_bytes())))
    rows=[];counts=Counter()
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if h in original or int(h[:2],16)>=32:
            continue
        W=body_width(c)
        s0=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        typ={(int(x.get('id')),x.get('Name')):x.get('Type') or x.tag for x in xml(s0) if x.get('id') and x.get('Name')}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            i,b=s['id'],s['data']
            try:
                nodes=[(a,k,typ[k,n]) for a,_,k,n in candidates(b,features_tag(b)) if (k,n) in typ]
            except (AssertionError,IndexError,struct.error,UnicodeError,ValueError):
                counts["featureIndexUnavailable"]+=1
                continue
            starts=[n[0] for n in nodes]
            for m in PAIR.finditer(b):
                q=m.start()-20
                if not prefix(b,q):continue
                start=component(b,q,W)
                if start is None or start<16:continue
                z=start-2
                if not short(struct.unpack_from('<H',b,z-2)[0]):continue
                counts['components']+=1
                mode,value=struct.unpack_from('<Id',b,z-14)
                if mode!=1 or not math.isfinite(value) or not 1e-8<abs(value)<1:
                    continue
                j=bisect_right(starts,z-14)-1
                if j<0:continue
                fnode,fid,kind=nodes[j]; fitted=naming(b,q+38)
                rows.append(dict(file=h,stream=i,code=c,at=z-14,end=z,scalarAt=z-10,
                                 containing=fid,following=fitted[2] if fitted else -1,left=-1,type=kind))
    out.write_text(json.dumps(dict(rows=rows,counts=counts),separators=(',',':'))+'\n')
    print(counts,len(rows),len({r['file'] for r in rows}))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
