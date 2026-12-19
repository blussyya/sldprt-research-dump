"""Read compact atom lists whose keys and edges match the following graph."""
from collections import Counter
import json
from pathlib import Path
import re
import struct
import sys

root,maps,S=map(Path,sys.argv[1:])
S=S.resolve()
sys.path.insert(0,str(S/'EXP582'))
from linked_atom_graph import CLASS,inputs,rows,u32,verify_graph


def compact(b,a,n,count):
    if a<0 or u32(b,a)!=n:
        return None
    p=a+4
    q=p+8*n
    if u32(b,q+4)!=count:
        return None
    keys=list(struct.iter_unpack('<II',b[p:q]))
    edges=list(struct.iter_unpack('<II',b[q+8:q+8+8*count]))
    return keys,u32(b,q),edges


def compare(candidate,known,direct):
    if not candidate:
        return False
    keys,_,edges=candidate
    return ({k for k,_ in keys}==known and len(set(edges))==len(edges)
            and {(p,c)for c,p in edges}==direct)


found=[]
counts=Counter()
for f in inputs(root,maps):
    counts['files']+=1
    for stream in f['streams']:
        if stream['type']!='CMgr':
            continue
        b=stream['data']
        for m in re.finditer(re.escape(CLASS),b):
            try:
                graph,_,_=rows(b,m.start())
                verify_graph(graph,Counter())
            except (ValueError,IndexError,struct.error):
                continue
            keys={r[0]for r in graph}
            directed={(r[0],k)for r in graph for k in r[2][1]}
            n,e=len(keys),len(directed)
            g=m.start()-8
            candidates=[]
            for trailer in range(0,69,4):
                a=g-trailer-12-8*(n+e)
                try:c=compact(b,a,n,e)
                except struct.error:continue
                if compare(c,keys,directed):
                    candidates.append((a,trailer,c))
            r=dict(file=f['sha'],stream=stream['id'],code=f['version'],graph=g,knownKeys=n,knownEdges=e)
            counts['graphs']+=1
            if len(candidates)!=1:
                counts['noUniqueCompactList']+=1
                found.append(r)
                continue
            a,trailer,(key_rows,middle,links)=candidates[0]
            end=g-trailer
            shifted=[]
            for dx in (-4,-2,2,4):
                try:v=compact(b,a+dx,n,e)
                except struct.error:v=None
                shifted.append(compare(v,keys,directed))
            counts['exactLists']+=1
            counts['keyRows']+=n
            counts['edgeRows']+=e
            counts['zeroTrailer32']+=b[end:g]==bytes(32)
            counts['nonemptyEdges']+=bool(e)
            counts['fullForwardControl']+=set(links)==directed and bool(e)
            counts['shiftedControl']+=sum(shifted)
            counts['nonzeroSecondKeyWords']+=sum(v!=0 for _,v in key_rows)
            r.update(start=a,end=end,trailerBytes=trailer,trailerAllZero=b[end:g]==bytes(trailer),
                     keys=key_rows,middle=middle,links=links,shifted=shifted,
                     matchesUnreversed=bool(e) and set(links)==directed)
            found.append(r)
print(json.dumps(dict(counts=counts,rows=found),indent=1))
