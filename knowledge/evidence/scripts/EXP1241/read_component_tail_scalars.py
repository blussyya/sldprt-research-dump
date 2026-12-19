"""Check the scalars next to topology component tags against scope dimensions."""
from bisect import bisect_right
from collections import Counter,defaultdict
from pathlib import Path
import json
import math
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,203,266,268,458,567)]
from arrays import inputs
from feature_nodes import candidates, features_tag, xml
from named_scalars import generic
from short_reference_prefixes import component,body_width,short
from standalone_topology_prefixes import prefix
from topology_naming_rows import naming


def main(root,maps,source,out):
    selections=defaultdict(list)
    for h,c,i,k,a,z,x,y,_ in json.load(open(source))['rows']:
        if k=='Config-N-ResolvedFeatures' and x in ('copiedNamingLink.savedSecond','checkedCopiedName.nativeWord7') and y=='topologyComponent.innerTag' and z-a>=14:
            selections[h,i].append((a,z,x))
    C=Counter();classes=defaultdict(Counter);body=Counter();rows=[];unique=Counter()
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']; W=body_width(c)
        ks=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        tags={(int(x.get('id')),x.get('Name')):x.get('Type') or x.tag for x in xml(ks) if x.get('id') and x.get('Name')}
        for s in f['streams']:
            i,b=s['id'],s['data']; Q=selections.pop((h,i),[])
            if not Q:
                continue
            K=features_tag(b)
            nodes=[(a,j,tags[j,n]) for a,z,j,n in candidates(b,K) if (j,n) in tags]
            A=[a for a,_,_ in nodes]; dims=defaultdict(list)
            for a,e,p,n,k in generic(b,K,c):
                q=bisect_right(A,a)-1
                if k=='D' and 0<=q:
                    for d in (0,4):
                        v=struct.unpack_from('<d',b,p+d)[0]
                        if math.isfinite(v):dims[nodes[q][1]].append((n,p+d,v,d))
            for a,z,x in Q:
                C['gaps']+=1
                # The ledger starts at the inner class tag, after an outer short tag.
                q=z+4+W+3
                if q+54>len(b) or not prefix(b,q) or component(b,q,W)!=z+4:
                    q=z+2+W+3
                    if q+54>len(b) or not prefix(b,q) or component(b,q,W)!=z+2:
                        continue
                C['components']+=1
                if not short(struct.unpack_from('<H',b,z-2)[0]):continue
                has=struct.unpack_from('<I',b,z-14)[0]
                y=struct.unpack_from('<d',b,z-10)[0]
                if has!=1 or not math.isfinite(y) or not 1e-8<abs(y)<1:
                    continue
                C['scalars']+=1
                j=bisect_right(A,a)-1
                if j<0:continue
                fid,ty=nodes[j][1:]; classes[ty]['rows']+=1; unique[y]+=1
                after=naming(b,q+38); left=naming(b,a-16) if x=='copiedNamingLink.savedSecond' else None
                choices=(fid,after[2] if after else -1,left[2] if left else -1)
                hits=[[(n,p,d) for n,p,v,d in dims[jj] if abs(v-y)<1e-14] for jj in choices]
                for label,L in zip(('enclosing','following','left'),hits):
                    C[label]+=bool(L);classes[ty][label]+=bool(L)
                for d in (-4,-2,2,4):
                    y0=struct.unpack_from('<d',b,z-10+d)[0]
                    C['shiftedLocal']+=any(1e-8<abs(y0)<1 and abs(y0-v)<1e-14 for n,p,v,v0 in dims[fid])
                body[c]+=1
                rows.append(dict(file=h,code=c,stream=i,at=a,end=z,prefix=q,scalarAt=z-10,
                                 containing=fid,following=choices[1],left=choices[2],type=ty,hits=hits))
    assert not selections
    out.write_text(json.dumps(dict(rows=rows,counts=C,types=classes,byCode=body),separators=(',',':'))+'\n')
    print(C);print(dict(classes));print(body);print(unique.most_common(12))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
