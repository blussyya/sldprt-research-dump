"""Verify a parent-first CMgr list against the independently parsed detailed graph."""
from collections import Counter
from hashlib import sha256
import base64
import json
import lzma
from pathlib import Path
import struct
import sys

S, mode = Path(sys.argv[1]).resolve(), sys.argv[2]
sys.path.insert(0,str(S/'EXP582'))
from linked_atom_graph import CLASS,rows,verify_graph

expected=json.load(lzma.open(S/'EXP1110'/f'{mode}-rosters.json.xz'))['rows']
by_file={}
for r in expected:by_file.setdefault(r['file'],[]).append(r)
if len(sys.argv)>3 and sys.argv[3]=='keys':
    print(json.dumps(sorted(by_file)))
    raise SystemExit

I=struct.Struct('<I')
def get(b,p):
    return I.unpack_from(b,p)[0]

def candidates(b,g):
    for trailer in (24,32):
        z=g-trailer
        if z<24 or b[z:g]!=bytes(trailer):continue
        for n in range(2,min(4096,(z-4)//8)+1):
            p=z-4-8*n
            m=n-1
            a=p-8-8*m
            if a<0 or get(b,p)!=n or get(b,a)!=m or get(b,p-4)!=0:continue
            K=list(struct.iter_unpack('<II',b[p+4:z]))
            ids=[k for k,_ in K]
            if any(not 0<k<65536 for k in ids)or ids!=sorted(set(ids)):continue
            links=list(struct.iter_unpack('<II',b[a+4:p-4]))
            keys=set(ids)
            if {k for x in links for k in x}!=keys:continue
            parent=dict(links)
            if len(parent)!=m or any(k==v for k,v in links):continue
            root,=keys-parent.keys()
            seen={root}
            todo=list(parent)
            while todo:
                k=todo.pop();visited=set()
                while k not in seen and k not in visited:
                    visited.add(k);k=parent[k]
                if k in visited:break
                seen.update(visited)
            if len(seen)!=n:continue
            yield a,p,z,trailer,ids,links


C=Counter()
proof=[]
for line in sys.stdin:
    h,enc=json.loads(line)
    b=base64.b64decode(enc,validate=True)
    for r in by_file.pop(h):
        g=r['graph']
        assert b.startswith(CLASS,g+8)
        R,_,_=rows(b,g+8)
        verify_graph(R,Counter())
        ids={q[0]for q in R}
        edges={(q,u[0])for u in R for q in u[2][1]}
        assert len(ids)==r['knownKeys'] and len(edges)==r['knownEdges']
        C['detailedGraphs']+=1
        cand=list(candidates(b,g))
        passed=[]
        for a,p,z,t,keys,links in cand:
            names=set(keys)
            if not edges or not ids<=names:continue
            exact={q for q in links if all(x in ids for x in q)}
            if exact==edges:
                passed.append((a,p,z,t,keys,links))
        if len(passed)!=1:continue
        a,p,z,t,keys,links=passed[0]
        shifted=0
        for k,expect in ((a,len(links)),(p,len(keys))):
            shifted+=sum(k+sh>=0 and get(b,k+sh)==expect for sh in (-4,-2,2,4))
        shortcuts=[]
        for count in range(1,len(links)):
            start=p-8-8*count
            if start<=a or get(b,start)!=count:continue
            short=list(struct.iter_unpack('<II',b[start+4:p-4]))
            if any(not 0<u<65536 or not 0<v<65536 or u==v for u,v in short):continue
            absent=set(keys)-{k for q in short for k in q}
            shortcuts.append([start,count,len(absent)])
        proof.append(dict(h=h,stream=r['stream'],code=r['code'],graph=g,edgeCountAt=a,rosterCountAt=p,end=z,trailer=t,
            keys=len(keys),edges=len(links),selectedGraphKeys=sorted(ids),selectedGraphEdges=sorted(edges),
            shiftControls=shifted,shortcuts=shortcuts,recordSHA256=sha256(b[a:z]).hexdigest()))
assert not by_file
print(json.dumps(dict(counts=C,rows=sorted(proof,key=lambda r:(r['h'],r['graph']))),separators=(',',':')))
