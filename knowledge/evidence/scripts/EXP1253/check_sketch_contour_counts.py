"""Read positive contour counts with literal chain and saved curve evidence."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import struct
import sys

from check_sketch_plane_continuations import EARLY,inputs,load,safe_arrays,short,u16,u32

NAME=b'moSketchChain_c'
CLASS=struct.pack('<3H',65535,1,len(NAME))+NAME

def chains(b,p,z,serial):
    n,w=struct.unpack_from('<II',b,p)
    if n!=w or not 1<=n<=128 or not b.startswith(CLASS,p+8):
        return None
    q=p+8; recent=None; items=[]
    for i in range(n):
        if b.startswith(CLASS,q):
            x=q+len(CLASS)
        else:
            tag=u16(b,q)
            if not short(tag) or (recent is not None and recent!=tag):
                return None
            recent=tag
            x=q+2
        m=u16(b,x); a=x+2; end=a+4*m
        if not 1<=m<=4096 or end+60>z:
            return None
        values=struct.unpack_from(f'<{m}I',b,a)
        if not all(j in serial for j in values):
            return None
        if u32(b,end+6)!=6 or u32(b,end+10)!=0xffffffff:
            return None
        q=end+22+38
        items.append((x,m,q))
    if not (q+23==z and u32(b,q)==3 and b[q+4]==1 and not any(b[q+5:q+15])
            and u32(b,q+15)==100000 and not any(b[q+19:z])):
        return None
    return items

def main(root,maps,source,out):
    start=defaultdict(list)
    for r in load(source)['rows']:
        start[r['file'],r['stream']].append(r)
    files={h for h,_ in start}
    stats=Counter(); rows=[]; rejected=[]
    for f in inputs(root,maps):
        h,c=f['sha'][:8],f['version']
        if h not in files:
            continue
        for s in f['streams']:
            i,b=s['id'],s['data']; candidates=start.pop((h,i),())
            if not candidates:
                continue
            geo={r[0]:r for r in safe_arrays(b,c)}
            for r in candidates:
                x,z=r['scalarStart'],r['plane']; d,v,t=EARLY[c]
                a=x-v-4; p=a+d; reg=p+82
                tag=u16(b,reg); head=u16(b,a+14)
                if tag not in (0,head) or tag!=0 and u16(b,reg+2):
                    continue
                q=reg+(4 if tag else 2)+t
                if z-q<31 or any(b[reg+(4 if tag else 2):q]):
                    continue
                n,w=struct.unpack_from('<II',b,q)
                stats['comparableCountPair']+=1
                stats['equalCountPair']+=n==w
                if n!=w:
                    rejected.append((h,i,c,q,n,w))
                if not n or not b.startswith(CLASS,q+8):
                    continue
                stats['literalFirstChain']+=1
                S=geo[r['sketchArray']]
                serial={u32(b,j[1]) for group in S[3:5] for j in group}
                items=chains(b,q,z,serial)
                if items is None:
                    stats['notFullyBounded']+=1
                    continue
                stats['checkedGroups']+=1
                stats['checkedChains']+=len(items)
                stats['checkedChainMembers']+=sum(v[1] for v in items)
                stats['shiftedFirstCount']+=sum(chains(b,q+d,z,serial) is not None for d in (-4,-2,2,4))
                rows.append(dict(file=h,stream=i,code=c,feature=r['sketch'],countAt=q,plane=z,chains=items))
    assert not start
    rows.sort(key=lambda r:(r['file'],r['stream'],r['countAt']))
    out.write_text(json.dumps(dict(counts=stats,rows=rows,unequalCountPairs=sorted(rejected)),sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(stats,sort_keys=True))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
