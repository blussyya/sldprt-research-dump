"""EXP-224. Check sketch arrays embedded in configuration archives."""
import gzip
import hashlib
import json
import math
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
for version in (183,192,210,222):
    sys.path.insert(0,str(BASE/f'EXP{version}'))
from arrays import arrays,inputs,u16,u32
from equations import MGR,relation_rows
from header_logs import count
from virtual import recover

CONFIG=re.compile(r'(?:Contents/)?Config-(\d+)(?:-ResolvedFeatures)?$',re.I)
HANDLES=re.compile(rb'\xff\xff\x01\x00([\x0d-\x27])\x00(moSkDimHandle[A-Za-z0-9_]+)')
SKETCH=b'\xff\xff\x01\x00\x08\x00sgSketch'
TOL=1e-9  # metres


def fingerprint(b,r):
    _,_,p,l,a,_=r
    if len(p)<2 or not(l or a):
        return None
    xy=tuple(struct.unpack_from('<dd',b,x[3]+2) for x in p)
    edges=tuple((u16(b,x[3]),u16(b,x[3]+2),u16(b,x[2]) if k else None)
                for k,rows in enumerate((l,a)) for x in rows)
    slots=tuple(u32(b,x[1]+(6 if k==0 else 4)) for k,rows in enumerate((p,l,a)) for x in rows)
    return (len(p),len(l),len(a)),edges,slots,xy


def checked(b,r):
    _,edge,_,xy=fingerprint(b,r)
    tested=0
    maximum=0.
    for x,y,z in edge:
        if max(x,y,z if z is not None else 0)>=len(xy):
            return "unresolvedSlot"
        if z is not None and x!=y:
            err=abs(math.dist(xy[x],xy[z])-math.dist(xy[y],xy[z]))
            maximum=max(maximum,err)
            if err>TOL:
                return "radiusMismatch"
            tested+=1
    return tested,maximum


def parent_handles(b):
    out=[]
    for m in HANDLES.finditer(b):
        n=m[1][0]
        k=m[2][:n]
        if len(k)==n:
            out.append([m.start(),m.start()+6+n,k.decode('ascii')])
    return out


def main(root,maps,dest):
    visits=set()
    stats=Counter()
    by=defaultdict(Counter)
    links=Counter()
    ranges=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        if d in visits:
            continue
        visits.add(d)
        primary=defaultdict(list)
        embedded=[]
        for s in f['streams']:
            if s['type'] not in ('Config-N','Config-N-ResolvedFeatures'):
                continue
            m=CONFIG.fullmatch(s['name'])
            if not m:
                continue
            i=s['id']
            b=s['data']
            config=int(m[1])
            base=list(arrays(b,code))
            added,_=recover(b,code,base)
            if s['type']=='Config-N-ResolvedFeatures':
                for r in [*base,*(x[0] for x in added)]:
                    shape=fingerprint(b,r)
                    if shape:
                        primary[config].append(shape)
                continue
            p=b.find(MGR)
            eq=[]
            if p>=0:
                offset,n=count(b,p+len(MGR))
                if n:
                    eq=relation_rows(b,offset,n)
            marks=parent_handles(b)
            for r in [*base,*(x[0] for x in added)]:
                sig=fingerprint(b,r)
                if sig is None:
                    continue
                embedded.append([i,b,config,eq,marks,r,sig])
        for i,b,config,eq,marks,r,sig in embedded:
            a,z,pts,lines,arcs,is_declared=r
            v=checked(b,r)
            if isinstance(v,str):
                stats[v]+=1
                continue
            nn,largest=v
            g=by[code]
            g['sketches']+=1
            g['arcsCompared']+=nn
            g['bytes']+=z-a
            g['points']+=len(pts)
            g['lines']+=len(lines)
            g['arcs']+=len(arcs)
            stats['primaryArrayComparisons']+=sum(len(v) for v in primary.values())
            g['comparedToAnyPrimaryArray']+=any(primary.values())
            g['sameConfigHasParsedPrimary']+=bool(primary[config])
            for k,n in enumerate(('counts','topology','entityIds','exactXY')):
                g[n+'MatchesAnyPrimary']+=any(q[:k+1]==sig[:k+1]
                                             for rs in primary.values() for q in rs)
                g[n+'MatchesSameConfiguration']+=any(q[:k+1]==sig[:k+1]
                                                      for q in primary[config])
            in_equation=[j for j,(x,y) in enumerate(zip(eq,eq[1:])) if x[2]<=a<z<=y[0]]
            assert len(in_equation)<=1
            g['betweenEquationStrings']+=len(in_equation)
            matched=None
            sketch_tag=a-(len(SKETCH) if is_declared else 2)
            widths={12000:102,15000:106,18000:110}
            if code in widths:
                lhs=sketch_tag-widths[code]
                for x,y,k in marks:
                    if y==lhs:
                        matched=[x,y,k,sketch_tag]
                if matched:
                    g['handleAtCheckedWidth']+=1
                    links[f'{code}/{matched[2]}']+=1
            ranges.append([d,i,config,a,z,len(pts),len(lines),len(arcs),nn,largest,in_equation,matched])
    for v in by.values():
        stats.update(v)
    out=json.dumps(sorted(ranges),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(out,mtime=0))
    print(json.dumps(dict(counts=stats,bySaveCode=by,handles=links,
                          rangesSHA256=hashlib.sha256(out).hexdigest()),sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
