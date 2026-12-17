"""EXP-366. Test the ordering of the third feature-conversion table."""
import gzip
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,203)]
from arrays import inputs,u32
from feature_nodes import xml


def main(root,maps,source,dest):
    rows={}
    for r in json.loads(gzip.decompress(source.read_bytes())):
        if r[2]==16000:
            rows[r[0],r[1]]=r
    counts=[]
    spans=[]
    for f in inputs(root,maps):
        ss={s['type']:s for s in f['streams']}
        key=ss.get('KeyWords',ss.get('KeyWords__ZLB'))
        ids={int(x.get('id')) for x in xml(key) if x.get('id')} if key else set()
        for s in f['streams']:
            r=rows.pop((f['sha'],s['id']),None)
            if r is None:
                continue
            d,i,c,_,_,a,ae,b,be,k,ke,_,_,_,n,four=r
            raw=s['data']
            first=[u32(raw,a+30*j+20) for j in range(n)]
            second=[u32(raw,b+16*j+12) for j in range(n)]
            third=[u32(raw,k+8*j+4) for j in range(n)]
            parameters=[u32(raw,v+2) for start,u,v,end in four]
            fourth={u32(raw,start):u32(raw,v+2) for start,u,v,end in four}
            ordered1=[fourth[x] for x in first]
            ordered2=[fourth[x] for x in second]
            c0=Counter(entries=n,firstOrder=sum(x+22==k for x,k in zip(ordered1,third)),
                       secondOrder=sum(x+22==k for x,k in zip(ordered2,third)),
                       fourthOrder=sum(x+22==k for x,k in zip(parameters,third)),
                       firstOrderShiftDown=sum(x+21==k for x,k in zip(ordered1,third)),
                       firstOrderShiftUp=sum(x+23==k for x,k in zip(ordered1,third)),
                       thirdLeadingOnes=sum(u32(raw,k+8*j)==1 for j in range(n)),
                       fourthValuesInKeywords=sum(x in ids for x in parameters))
            hist=Counter(zip(ordered1,third))
            counts.append([d[:8],i,c,c0,sorted([a,b,j] for (a,b),j in hist.items())])
            spans.append([d,i,c,[(k+8*j,k+8*j+4,k+8*j+8) for j in range(n)],
                          [(v+2,v+6) for start,u,v,end in four]])
    assert not rows
    raw=json.dumps(sorted(spans),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(archives=sorted(counts),rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
