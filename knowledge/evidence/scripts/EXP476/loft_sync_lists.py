"""Check the counted fixed-width loft synchronization list."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import math
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{i}') for i in (183,184,192,195,199,474)]
from arrays import inputs, arrays, u32
from later import extra
from names import candidates, features_tag
from parameters import keyword
from profile_wire_prefix import SYNC
from source_refs import indexed_sketches
from virtual import recover

STRIDE=487
VERSION=struct.pack('<3iI',-12345,-12345,-12345,0)
KEY=struct.Struct('<II')
CONTROL=struct.Struct('<d4Id')


def loop_reads(b,a,p,ids):
    n=struct.unpack_from('<H',b,a-2)[0]
    if not 2<=n<=256 or p+n*STRIDE>len(b):
        return None
    end=p+n*STRIDE-2
    repeat=struct.unpack_from('<H',b,p+STRIDE-2)[0]
    if repeat<0x8000 or b[end:end+2]==b[p+STRIDE-2:p+STRIDE]:
        return None
    contact=b[p:p+4]
    if (any(t<0x8000 for t in struct.unpack('<2H',contact)) or
        b[p+2:p+4]!=b[p+211:p+213]):
        return None
    rows=[]
    for j in range(n):
        r=p+j*STRIDE
        if j and b[r-2:r]!=b[p+STRIDE-2:p+STRIDE]:
            return None
        if b[r:r+4]!=contact or b[r+209:r+213]!=contact:
            return None
        if b[r+115:r+131]!=VERSION or b[r+324:r+340]!=VERSION:
            return None
        ref=KEY.unpack_from(b,r+83)
        if ref!=KEY.unpack_from(b,r+292) or ref[0] not in ids:
            return None
        param,t0,t1,left,right,unit=CONTROL.unpack_from(b,r+175)
        if not math.isfinite(param) or t0!=1 or unit!=1:
            return None
        rows.append([r,ref,param,t1,left,right])
    return end,rows


def sketch_ids(b,code):
    parts=list(candidates(b,features_tag(b)))
    known=list(arrays(b,code))
    rec,_=recover(b,code,known)
    all_arrays=sorted([*known,*[r[0] for r in rec]])
    ends={id(r[2]):r[1] for r in all_arrays}
    _,targets=indexed_sketches(b,all_arrays,parts)
    idx=defaultdict(set)
    for (ident,_),selected in targets.items():
        if len(selected)!=1:
            continue
        pts,lines,arcs=selected[0]
        index=ends[id(pts)]
        try:
            later=extra(b,index,code)
        except (AssertionError, IndexError,struct.error):
            later=[]
        idx[ident].update(u32(b,x[1]+4) for x in [*lines,*arcs,*later])
    return idx


def main(root,maps):
    counts=Counter()
    result=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        counts['files']+=1
        if code!=16000:
            continue
        ss=f['streams']
        key=next((s for s in ss if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        keys,_=keyword(key) if key else ({},{})
        valid={x[0] for x in keys}
        for st in ss:
            if st['type']!='Config-N-ResolvedFeatures':
                continue
            b=st['data']
            for m in re.finditer(re.escape(SYNC),b):
                a,p=m.span()
                counts['declarations']+=1
                if a<2:
                    continue
                fit=loop_reads(b,a,p,valid)
                if fit is None:
                    continue
                end,rows=fit
                ids=sketch_ids(b,code)
                chains=defaultdict(list)
                for r,ref,param,flag,left,right in rows:
                    chains[ref].append([r,param,flag,left,right])
                seen=[]
                for ref,chain in chains.items():
                    n=len(chain)
                    pairs=list(zip(chain,chain[1:]+chain[:1]))
                    closed=all(x[-1]==y[-2] for x,y in pairs)
                    regular=all((y[1]-x[1])%n==1 for x,y in pairs)
                    half=all(x[1]%1==.5 for x in chain)
                    test={w for r in chain for w in r[-2:]}
                    saved=ids.get(ref[0],set())
                    seen.append([n,closed,regular,half,len(test),len(saved),
                                 len(test&saved)])
                counts['lists']+=1
                counts['records']+=len(rows)
                counts['matchedReferencePairs']+=len(rows)
                counts['closedCycles']+=sum(c[1] for c in seen)
                counts['unitStepCycles']+=sum(c[2] for c in seen)
                counts['halfParameters']+=sum(c[0] for c in seen if c[3])
                safe=[[r,param,flag] for r,ref,param,flag,left,right in rows]
                result.append([d,code,st['id'],a-2,a,p,end,safe,seen])
    return dict(counts=counts,ranges=sorted(result))


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
