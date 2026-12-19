"""Place the checked sketch-name fields inside the existing EXP-1222 gaps."""
from collections import Counter, defaultdict
import importlib.util
import json
import lzma
from pathlib import Path
import sys


def load(p):
    return json.loads(lzma.decompress(p.read_bytes()) if p.suffix=='.xz' else p.read_bytes())


def eligible(base,index):
    spec=importlib.util.spec_from_file_location('exp1281_coverage',base/'EXP1281'/'coverage.py')
    a=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(a)
    keys=defaultdict(list)
    for h,c,i,k,p,q,l0,l1,*_ in load(index)['rows']:
        if c==9000 and k=='Config-N-ResolvedFeatures' and l0=='legacySketchSuffix.firstSegmentNumber' and l1=='legacySketchSuffix.closingSketchId':
            keys[h,i].append([p,q])
    stream_keys={(h[:8],i):(h,i) for h,i in keys}
    ledger={(h,i):r for h,i,r in a.read(186,'ledger') if (h,i) in stream_keys}
    files=a.read(186,'atlas')
    sizes={(h[:8],i):files[h][4][i][1] for h,i in keys}
    for n in a.ATLAS_DELTAS:
        for h,i,j,patch in a.checked(n,'delta'):
            k=h,i
            if j is None and k in ledger:
                ledger[k]=a.merge(ledger[k],patch,sizes[k])
    selected={}
    for (h,i),rr in sorted(keys.items()):
        lay=ledger[h[:8],i]
        selected[h,i]=[[max(p,r),min(q,s)]for p,q in rr for r,s,label,*_ in lay
                       if label=='outside' and max(p,r)<min(q,s)]
    return selected


def apply(eligible,wanted):
    out,left=[],[]
    assert all(a[1]<=b[0] for a,b in zip(wanted,wanted[1:]))
    for p,q in eligible:
        cur=p
        for a,z,k in wanted:
            lo,hi=max(a,cur),min(z,q)
            if lo>=hi:
                continue
            if cur<lo:
                left.append([cur,lo])
            out.append([lo,hi,'legacySketchNames.'+k])
            cur=hi
        if cur<q:
            left.append([cur,q])
    return out,left


def main(base,index,proof,out):
    selected=eligible(base,index)
    records=defaultdict(list)
    for d,i,*_,r in load(proof)['rows']:
        records[d,i].extend(r)
    by=Counter()
    proposed,left=[],[]
    for k,v in selected.items():
        rr,rem=apply(v,sorted(records[k]))
        if rr:
            proposed.append([*k,rr])
        if rem:
            left.append([*k,rem])
        for a,z,label in rr:
            by[label]+=z-a
    n=sum(by.values())
    u=sum(v for k,v in by.items() if k.endswith('Unknown'))
    remaining=sum(z-a for _,_,rr in left for a,z in rr)
    assert n+remaining==sum(z-a for rr in selected.values()for a,z in rr)
    body=dict(added=n,unknown=u,remaining=remaining,byLabel=by,proposals=proposed,left=left)
    out.write_text(json.dumps(body,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps({k:v for k,v in body.items()if k not in ('proposals','left')},sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
