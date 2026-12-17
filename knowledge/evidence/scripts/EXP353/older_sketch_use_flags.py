"""EXP-353. Compare older saved use words with flagged lines and arcs."""
import gzip
import hashlib
import json
import sys
from collections import Counter,defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP183'))
from arrays import inputs,u16


def tally(size,rows,skip):
    used,centres=Counter(),Counter()
    for i,(_,q,_,l,r,m) in enumerate(rows):
        if skip(i):
            continue
        assert max(l,r,m or 0)<size
        used.update((l,r))
        if m is not None:
            used[m]+=1
            centres[m]+=1
    return [used[i] for i in range(size)],[centres[i] for i in range(size)]


def main(root,maps,spans,dest):
    work=defaultdict(list)
    for d,i,c,a,z,pts,ll,ar in json.loads(gzip.decompress(spans.read_bytes())):
        work[d,i].append((a,pts,ll+ar))
    by=defaultdict(Counter)
    scores=defaultdict(Counter)
    expanded=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        for s in f['streams']:
            b=s['data']
            for a,pts,rows in work.pop((d,s['id']),[]):
                c=by[code]
                size=len(pts)
                use=[u16(b,q+20) for _,q,_,_ in pts]
                ctr=[u16(b,z-42) for _,_,z,_ in pts]
                offs=[q-(10 if code==1950 else 11) for _,q,*_ in rows]
                off_alt=[start+41 for start,*_ in rows]
                plain,plain_ctr=tally(size,rows,lambda i:False)
                filtered,filtered_ctr=tally(size,rows,lambda i:b[offs[i]]&1)
                c['sketches']+=1
                c['points']+=size
                c['segments']+=len(rows)
                c['lowBitSet']+=sum(b[p]&1 for p in offs)
                c['plainUseDifferences']+=sum(x!=y for x,y in zip(use,plain))
                c['filteredUseDifferences']+=sum(x!=y for x,y in zip(use,filtered))
                c['plainCentreDifferences']+=sum(x!=y for x,y in zip(ctr,plain_ctr))
                c['filteredCentreDifferences']+=sum(x!=y for x,y in zip(ctr,filtered_ctr))
                c['fixedMarkerBitDiffersFromDataRelativeBit']+=sum(
                    (b[p]&1)!=(b[q]&1) for p,q in zip(offs,off_alt))
                for shift in (-2,-1,0,1,2):
                    for bit in range(8):
                        alt,alt_ctr=tally(size,rows,lambda i:b[offs[i]+shift]&(1<<bit))
                        label=f'{shift}:{bit}'
                        scores[code][label]+=sum(x!=y for x,y in zip(use,alt))+sum(x!=y for x,y in zip(ctr,alt_ctr))
                expanded.append([d,s['id'],code,a,[[p,b[p]&1] for p in offs]])
    assert not work
    raw=json.dumps(sorted(expanded),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    total=Counter()
    for c in by.values():
        total.update(c)
    cs=Counter()
    for c in scores.values():
        cs.update(c)
    print(json.dumps(dict(totals=total,byCode=by,combinedErrorByOffsetAndBit=cs,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
