"""Place old Config-N fields only where the EXP-1281 atlas is still outside."""
from collections import Counter, defaultdict
import importlib.util
import json
import lzma
from pathlib import Path
import sys


def load(p):
    return json.loads(lzma.decompress(p.read_bytes()) if p.suffix=='.xz' else p.read_bytes())


def selection(base):
    sp=importlib.util.spec_from_file_location('exp1281_coverage',base/'EXP1281'/'coverage.py')
    atlas=importlib.util.module_from_spec(sp)
    sp.loader.exec_module(atlas)
    target=defaultdict(list)
    for d,i,c,a,z,n in load(base/'EXP1281'/'range-proposals.json.xz')['left']:
        if c==4400:
            target[d,i].append([a,z])
    keys={(d[:8],i):d for d,i in target}
    ledger={(d,i):r for d,i,r in atlas.read(186,'ledger') if (d,i) in keys}
    f=atlas.read(186,'atlas')
    sizes={(d[:8],i):f[d][4][i][1] for d,i in target}
    for n in atlas.ATLAS_DELTAS:
        for d,i,j,patch in atlas.checked(n,'delta'):
            k=d,i
            if j is None and k in keys:
                ledger[k]=atlas.merge(ledger[k],patch,sizes[k])
    selected={}
    for (d,i),rr in sorted(target.items()):
        selected[d,i]=[[max(a,p),min(z,q)] for a,z in rr
                       for p,q,label,*_ in ledger[d[:8],i]
                       if label=='outside' and max(a,p)<min(z,q)]
    assert sum(z-a for r in selected.values() for a,z in r)==18064
    return selected


def propose(eligible,rs):
    accepted,left=[],[]
    assert all(x[1]<=y[0] for x,y in zip(rs,rs[1:]))
    for a,z in eligible:
        t=a
        for p,q,label in rs:
            low,hi=max(t,p),min(z,q)
            if low>=hi:
                continue
            if t<low:
                left.append([t,low])
            accepted.append([low,hi,'oldConfigDimension.'+label])
            t=hi
        if t<z:
            left.append([t,z])
    return accepted,left


def main(base,p,out):
    seen={(d,i):r for d,i,details,r in load(p)['rows']}
    by=Counter()
    rows,left=[],[]
    for (d,i),ranges in selection(base).items():
        rp,rl=propose(ranges,seen[d,i])
        rows.append([d,i,rp])
        left.append([d,i,rl])
        for a,z,k in rp:
            by[k]+=z-a
    n=sum(by.values())
    unknown=sum(v for k,v in by.items() if k.endswith('Unknown'))
    open_bytes=sum(z-a for d,i,r in left for a,z in r)
    assert n+open_bytes==18064
    o=dict(rows=rows,left=left,byLabel=by,added=n,unknown=unknown,stillOutside=open_bytes)
    out.write_text(json.dumps(o,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps({k:v for k,v in o.items() if k not in ('rows','left')},sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
