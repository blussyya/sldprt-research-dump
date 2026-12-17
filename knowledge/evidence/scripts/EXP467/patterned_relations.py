"""Frame 127-byte patterned relations and check their line slots."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import math
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,192,193)]
from arrays import arrays, inputs, u16, u32
from relations import relation
from virtual import recover

KIND=struct.pack('<IH',57,2)
STRIDE=127
EPS=1e-9


def groups(b,code):
    for match in re.finditer(re.escape(KIND),b):
        a=match.start()-29
        if a<2:
            continue
        n=u16(b,a-2)
        if not 2<=n<=2048 or a+n*STRIDE>len(b):
            continue
        if b[a+STRIDE+29:a+STRIDE+35]!=KIND:
            continue
        aend=a+n*STRIDE
        try:
            entries=[relation(b,p,code,2) for p in range(a,a+n*STRIDE,STRIDE)]
        except (AssertionError, UnicodeError, IndexError, struct.error):
            continue
        if any(k!=57 or o!=29 or z!=a+j*STRIDE+107
               for j,(z,k,o,_) in enumerate(entries)):
            continue
        if len({h[0] for _,_,_,hs in entries for h in hs})!=1:
            continue
        links=[struct.unpack_from('<3H',b,a+j*STRIDE+109) for j in range(n)]
        if any(own!=j or max(left,right)>=n for j,(left,right,own) in enumerate(links)):
            continue
        reciprocal=sum(links[left][1]==j and links[right][0]==j
                       for j,(left,right,own) in enumerate(links))
        remaining=set(range(n))
        loops=[]
        if reciprocal==n:
            while remaining:
                start=min(remaining)
                here=start
                length=0
                while here in remaining:
                    length+=1
                    remaining.remove(here)
                    here=links[here][1]
                assert here==start
                loops.append(length)
        yield a,aend,[hs for _,_,_,hs in entries],reciprocal,sorted(loops)


def verify(b,code,a,entries):
    base=list(arrays(b,code))
    later,_=recover(b,code,base)
    possible=[r for r in [*base,*[q[0] for q in later]] if r[0]<a]
    if not possible:
        return None,Counter()
    p,z,pts,lines,arcs,_=max(possible,key=lambda r:r[0])
    xy=[struct.unpack_from('<dd',b,r[3]+2) for r in pts]

    def get(index):
        if not 0<=index<len(lines) or u32(b,lines[index][4])&1:
            return None
        u,v=struct.unpack_from('<HH',b,lines[index][3])
        return [xy[u],xy[v]] if max(u,v)<len(xy) else None

    def arc(index):
        if not 0<=index<len(arcs) or u32(b,arcs[index][4])&1:
            return None
        _,_,end,data,_,_=arcs[index]
        u,v=struct.unpack_from('<HH',b,data)
        n=u16(b,end)
        if max(u,v,n)>=len(xy):
            return None
        r=math.dist(xy[u],xy[n])
        if r<=EPS or abs(math.dist(xy[v],xy[n])-r)>EPS:
            return None
        return r,u==v

    def vector(pair):
        return tuple(y-x for x,y in zip(*pair))

    def center(pair):
        return tuple((x+y)/2 for x,y in zip(*pair))

    counts=Counter()
    offsets=[]
    relation_angles=[]
    for h1,h2 in entries:
        first=get(h1[1])
        arc1=arc(h1[1])
        for shift,key in ((0,'stored'),(-1,'previous'),(1,'next')):
            arc2=arc(h2[1]+shift)
            if arc1 is not None and arc2 is not None:
                counts[key+'ArcPairs']+=1
                counts[key+'ArcSameRadius']+=abs(arc1[0]-arc2[0])<=EPS
                counts[key+'BothClosed']+=arc1[1] and arc2[1]
        for shift,key in ((0,'stored'),(-1,'previous'),(1,'next')):
            second=get(h2[1]+shift)
            if first is None or second is None:
                continue
            dx,dy=vector(first)
            ex,ey=vector(second)
            l1,l2=math.hypot(dx,dy),math.hypot(ex,ey)
            if min(l1,l2)==0:
                continue
            counts[key+'Pairs']+=1
            counts[key+'Parallel']+=abs(dx*ey-dy*ex)<=EPS*l1*l2
            counts[key+'SameLength']+=abs(l1-l2)<=EPS
            if shift==0:
                relation_angles.append(math.atan2(dx*ey-dy*ex,dx*ex+dy*ey))
                offsets.append(tuple(y-x for x,y in zip(center(first),center(second))))
    if len(relation_angles)==len(entries) and len(entries)>2:
        angles=[min(abs(a),2*math.pi-abs(a)) for a in relation_angles]
        counts['lineGroupsOfOneAngle']+=max(angles)-min(angles)<EPS
        if not counts['lineGroupsOfOneAngle']:
            values=sorted(x%(2*math.pi) for x in [0,*relation_angles])
            steps=[y-x for x,y in zip(values,values[1:])]
            steps.append(values[0]+2*math.pi-values[-1])
            counts['lineGroupsOfUniformAngles']+=max(steps)-min(steps)<EPS
    if len(offsets)==len(entries) and len(entries)%4==0:
        for j in range(0,len(offsets),4):
            counts['GroupsOfFour']+=1
            counts['GroupsOfFourSameShift']+=all(math.dist(v,offsets[j])<=EPS
                                                for v in offsets[j:j+4])
    return [p,z,len(pts),len(lines),len(arcs)],counts


def main(root,maps):
    rows=[]
    totals=Counter()
    codes=defaultdict(Counter)
    for f in inputs(root,maps):
        d,c=f['sha'],f['version']
        totals['files']+=1
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            totals['streams']+=1
            b=s['data']
            for a,z,entries,reciprocal,loops in groups(b,c):
                sketch,g=verify(b,c,a,entries)
                stats=Counter(groups=1,relations=len(entries),bytes=z-a+2,reciprocal=reciprocal)
                stats.update(g)
                codes[c].update(stats)
                totals.update(stats)
                rows.append([d,c,s['id'],a-2,a,z,len(entries),sketch,reciprocal,loops,dict(g)])
    return dict(totals=totals,byCode=codes,offsets=sorted(rows))


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),indent=2,sort_keys=True))
