"""Read the counted three-point angle envelopes across save codes."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import math
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{i}') for i in (183,191,474,480)]
from arrays import arrays, inputs, u16, u32
from manager import string
from profile_wire_prefix import declared
from three_point_angle import ANGLE, MINUS, PARAM
from virtual import recover

ANGLE_PARAMETER=declared('moAngleParameter_c')
OLD_PARAMETER=bytes(7)+b'\x40'+MINUS+bytes(6)


def record(b,p,code):
    assert u32(b,p)==0
    x=p+4
    literal=b.startswith(ANGLE_PARAMETER,x)
    if literal:
        x+=len(ANGLE_PARAMETER)
    else:
        assert 0x8000<=u16(b,x)<65535
        x+=2
    assert 0x8000<=u16(b,x)<65535
    n,label=string(b,x+2)
    assert re.fullmatch(r'D[0-9]+',label)
    form=OLD_PARAMETER if code<10000 else PARAM
    v=n+len(form)
    assert b[n:v]==form
    value=struct.unpack_from('<d',b,v)[0]
    assert math.isfinite(value)
    offset=29 if code<10000 else 31 if code<18000 else 32
    a=v+offset
    assert u32(b,a)==43 and u16(b,a+4) in (2,3) and u16(b,a+6) in (0,1)
    start=a+(14 if code<10000 else 12)
    assert b[a+8:start]==bytes(start-a-8)
    tg=u16(b,start)
    assert 0x8000<=tg<65535
    slots=[]
    for h in range(start,start+36,12):
        assert u16(b,h)==tg and b[h+4:h+12]==MINUS+bytes(4)
        slots.append(u16(b,h+2))
    end=start+36
    return ([p,n,v,a,start,end,u16(b,a+4),u16(b,a+6),u16(b,end),slots],
            value,literal)


def read(b,a,p,code):
    n=u16(b,a-2)
    if not 1<=n<=1024:
        return []
    result=[]
    reused=None
    for j in range(n):
        try:
            r=record(b,p,code)
        except (AssertionError,UnicodeError,IndexError,ValueError,struct.error):
            break
        result.append(r)
        if j+1<n:
            end=r[0][5]
            try:
                tag=u16(b,end+2)
            except struct.error:
                break
            if not 0x8000<=tag<65535 or reused not in (None,tag):
                break
            reused=tag
            p=end+4
    return result


def geometry(b,code,a,rs):
    first=list(arrays(b,code))
    new,_=recover(b,code,first)
    prior=[r for r in [*first,*[v[0] for v in new]] if r[0]<a]
    if not prior:
        return None,[],Counter()
    p,z,points,lines,arcs,_=max(prior,key=lambda r:r[0])
    xy=[struct.unpack_from('<2d',b,r[3]+2) for r in points]
    ids=defaultdict(list)
    for i,r in enumerate(points):
        ids[u32(b,r[1]+6)].append(i)
    counts=Counter()
    result=[]
    for row,value,literal in rs:
        slots=row[-1]
        options=[slots if max(slots)<len(xy) else None,
                 [ids[j][0] for j in slots] if all(len(ids[j])==1 for j in slots) else None]
        residuals=[]
        for kind,idx in zip(('slot','id'),options):
            if idx is None:
                residuals.append(None)
                continue
            g=[]
            for middle,q in enumerate(idx):
                origin=xy[q]
                t,u=[(xy[j][0]-origin[0],xy[j][1]-origin[1])
                     for i,j in enumerate(idx) if i!=middle]
                if min(math.hypot(*t),math.hypot(*u))==0:
                    g.append(None)
                    continue
                angle=math.atan2(abs(t[0]*u[1]-t[1]*u[0]),t[0]*u[0]+t[1]*u[1])
                g.append(abs(angle-value))
            if any(x is not None for x in g):
                counts[kind+'Compared']+=1
            for i,x in enumerate(g):
                if x is not None and x<=1e-12:
                    counts[kind+'Vertex'+str(i)+'Matched']+=1
            residuals.append(g)
        result.append(residuals)
    return [p,z,len(points),len(lines),len(arcs)],result,counts


def main(root,maps):
    counts=Counter()
    codes=defaultdict(Counter)
    ranges=[]
    for f in inputs(root,maps):
        d,c=f['sha'],f['version']
        counts['files']+=1
        if c<9000:
            continue
        for st in f['streams']:
            if st['type']!='Config-N-ResolvedFeatures':
                continue
            b=st['data']; s=codes[c]
            for m in re.finditer(re.escape(ANGLE),b):
                a,p=m.span()
                s['declarations']+=1
                if a<2:
                    continue
                n=u16(b,a-2)
                rs=read(b,a,p,c)
                s['readRecords']+=len(rs)
                if not rs:
                    continue
                s['completeLists']+=n==len(rs)
                s['literalParameter']+=sum(literal for _,_,literal in rs)
                for r,_,_ in rs:
                    s['form'+str(r[6])]+=1
                    s['flag'+str(r[7])]+=1
                sketch,residual,g=geometry(b,c,a,rs)
                s.update(g)
                end=rs[-1][0][5]
                if n==len(rs):
                    s['bytesInCompleteLists']+=end-a+2
                ranges.append([d,c,st['id'],a-2,a,p,end,n,[r for r,_,_ in rs],
                               sketch,residual])
    for s in codes.values():
        counts.update(s)
    return dict(counts=counts,bySaveCode=codes,ranges=sorted(ranges))


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
