"""EXP-213. Join ordered sketch chains to segment P numbers."""
import gzip
import hashlib
import json
import re
import struct
import sys
from bisect import bisect_left
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
for version in (183,192):
    sys.path.insert(0,str(BASE/f'EXP{version}'))
from arrays import inputs,arrays,u16,u32
from virtual import recover

CHAIN=b'\xff\xff\x01\x00\x0f\x00moSketchChain_c'
TAIL=re.compile(bytes.fromhex('ffffffff00000000000000000500000005000000fffeff000000ffffffff'))


def records(b,a0):
    for m in TAIL.finditer(b,a0):
        t=m.start()-10
        flag,ordinal,kind=struct.unpack_from('<HII',b,t)
        if flag!=1 or kind not in (1,6) or ordinal>2000 or t+60>len(b):
            continue
        choices=[]
        # The count and object tag sit immediately before the counted u32 list.
        for n in range(1,min(4000,(t-a0)//4)+1):
            p=t-4*n-2
            if u16(b,p)!=n:
                continue
            if p==a0+len(CHAIN):
                a,tag=a0,0xffff
            else:
                a=p-2
                tag=u16(b,a)
                if not 0x8000<=tag<0xffff:
                    continue
            ids=struct.unpack_from(f'<{n}I',b,p+2)
            if all(0<k<=100000 for k in ids):
                choices.append([a,p,tag,ids])
        yield t,t+60,ordinal,kind,choices


def entities(b,r):
    _,_,points,lines,arcs,_=r
    a=defaultdict(list)
    d=defaultdict(list)
    for _,p,_,data,*_ in lines+arcs:
        x,y=struct.unpack_from('<HH',b,data)
        if max(x,y)>=len(points):
            continue
        a[u32(b,p)].append((x,y))
        d[u32(b,p+4)].append((x,y))
    return a,d


def closed(ids,by_key):
    rows=[by_key.get(k,[]) for k in ids]
    if any(len(r)!=1 for r in rows):
        return None
    start,=rows[0]
    for s,p in (start,start[::-1]):
        for row in rows[1:]:
            (a,z),=row
            if p==a:
                p=z
            elif p==z:
                p=a
            else:
                break
        else:
            if p==s:
                return True
    return False


def main(root,maps,dest):
    g=Counter()
    by_code=defaultdict(Counter)
    seen=set()
    rows=[]
    rejected=[]
    for f in inputs(root,maps):
        sha,code=f['sha'],f['version']
        if sha in seen:
            continue
        seen.add(sha)
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            a0=b.find(CHAIN)
            if a0<0:
                continue
            g['streamsWithDeclaration']+=1
            if b.count(CHAIN)!=1:
                g['multipleDeclarations']+=1
                continue
            base=list(arrays(b,code))
            rescued,_=recover(b,code,base)
            native=sorted([*base,*(r for r,_,_ in rescued)],key=lambda r:r[1])
            ends=[r[1] for r in native]
            indices=[entities(b,r) for r in native]
            accepted=[]
            for t,z,ordinal,kind,candidates in records(b,a0):
                g['tailCandidates']+=1
                g['candidatesWithHeader']+=bool(candidates)
                feasible=[]
                for a,p,tag,ids in candidates:
                    j=bisect_left(ends,a)-1
                    if j<0:
                        continue
                    by_p,by_id=indices[j]
                    pc=closed(ids,by_p)
                    ic=closed(ids,by_id)
                    if pc is True:
                        feasible.append([a,p,tag,ids,j,ic])
                if len(feasible)!=1:
                    rejected.append([sha[:8],s['id'],t,len(candidates),len(feasible)])
                    continue
                a,p,tag,ids,j,ic=feasible[0]
                by_p,by_id=indices[j]
                assert not accepted or accepted[-1][1]<=a
                g['resolvedChains']+=1
                g['fromClassDeclaration']+=tag==0xffff
                g['closedAsEntityIds']+=ic is True
                g['entityIdsAllExistWithoutClosing']+=ic is False
                g['closedAfterShiftByOne']+=closed([k+1 for k in ids],by_p) is True
                if len(ids)>=4:
                    g['canSwapInterior']+=1
                    alt=list(ids)
                    alt[1],alt[2]=alt[2],alt[1]
                    g['closedAfterInteriorSwap']+=closed(alt,by_p) is True
                by_code[code]['chains']+=1
                by_code[code]['entities']+=len(ids)
                by_code[code]['boundedBytes']+=z-a
                g['boundedBytes']+=z-a
                g['members']+=len(ids)
                accepted.append([a,z,ordinal,tag,native[j][0]])
                rows.append([sha,s['id'],a,p,t,z,native[j][0],tag,ordinal,kind,ids])
            groups=[]
            for a,z,ordinal,tag,anchor in accepted:
                if groups and groups[-1][-1][1]==a and groups[-1][-1][4]==anchor:
                    groups[-1].append([a,z,ordinal,tag,anchor])
                else:
                    groups.append([[a,z,ordinal,tag,anchor]])
            for group in groups:
                a=group[0][0]
                n=len(group)
                if tuple(u32(b,x) for x in (a-8,a-4))!=(n,n):
                    continue
                g['groupsWithMatchingCounts']+=1
                g['chainsInGroupsWithMatchingCounts']+=n
                g['fullGroupsInOrdinalOrder']+=[x[2] for x in group]==list(range(n))
    out=json.dumps(sorted(rows),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(out,mtime=0))
    print(json.dumps(dict(counts=g,bySaveCode=by_code,rejected=rejected,
                          rangesSHA256=hashlib.sha256(out).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
