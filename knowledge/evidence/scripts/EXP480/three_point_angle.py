"""Read a counted three-point angle group and the following relation lists."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import math
import re
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{i}') for i in (183,191,192,193,474)]
from arrays import arrays, inputs, u16, u32
from manager import string
from profile_wire_prefix import declared
from relations import relation
from virtual import recover

ANGLE=declared('sgValG3Dim')
THREE=struct.pack('<IHHI',43,2,1,0)
MINUS=bytes([255])*4
PARAM=bytes(7)+b'\x40'+MINUS+bytes(4)+bytes.fromhex('fffeff00')+bytes(2)


def one_angle(b,p):
    assert u32(b,p)==0 and u16(b,p+4)>=0x8000 and u16(b,p+6)>=0x8000
    z,name=string(b,p+8)
    assert re.fullmatch(r'D[0-9]+',name)
    assert b[z:z+22]==PARAM
    v=z+22
    value=struct.unpack_from('<d',b,v)[0]
    assert math.isfinite(value)
    a=v+32
    assert b[a:a+12]==THREE
    slots=[]
    for h in range(a+12,a+48,12):
        assert u16(b,h)>=0x8000 and b[h+4:h+12]==MINUS+bytes(4)
        slots.append(u16(b,h+2))
    return z,v,a,a+48,value,slots


def measured(b,code,a,values,axis):
    base=list(arrays(b,code))
    other,_=recover(b,code,base)
    source=[r for r in [*base,*[x[0] for x in other]] if r[0]<a]
    if not source:
        return None,[],{}
    p,z,points,lines,arcs,_=max(source,key=lambda r:r[0])
    xy=[struct.unpack_from('<2d',b,r[3]+2) for r in points]
    angles=[]
    for value,slots in values:
        if max(slots)>=len(xy):
            angles.append(None)
            continue
        left,middle,right=[xy[j] for j in slots]
        v=[x-y for x,y in zip(left,middle)]
        w=[x-y for x,y in zip(right,middle)]
        if min(math.hypot(*v),math.hypot(*w))==0:
            angles.append(None)
            continue
        angle=math.atan2(abs(v[0]*w[1]-v[1]*w[0]),v[0]*w[0]+v[1]*w[1])
        angles.append([value,angle,abs(value-angle)])
    g=Counter()
    for kind,slot in axis:
        for shift,word in ((0,'stored'),(-1,'prior'),(1,'next')):
            q=slot+shift
            if not 0<=q<len(lines):
                continue
            r=lines[q]
            u,v=struct.unpack_from('<HH',b,r[3])
            if max(u,v)>=len(xy):
                continue
            if u32(b,r[4])&1:
                g[word+'Flagged']+=1
                continue
            j=1 if kind==4 else 0
            g[word+'Active']+=1
            g[word+'Aligned']+=abs(xy[u][j]-xy[v][j])<=1e-9
    return [p,z,len(points),len(lines),len(arcs)],angles,dict(g)


def read_group(b,code,a,p):
    assert a>=2 and u16(b,a-2)==2
    first=one_angle(b,p)
    h=first[3]
    assert u16(b,h)==1 and 0x8000<=u16(b,h+2)<65535
    second=one_angle(b,h+4)
    h=second[3]
    assert u32(b,h)==3
    count1=h+4
    n=u16(b,count1)
    assert 1<=n<=1000
    q=count1+2
    singles=[]
    for _ in range(n):
        end,kind,o,hs=relation(b,q,code,1)
        assert end==q+55 and o==29 and kind in (4,5)
        singles.append([q,end,kind,hs[0][1]])
        q=end
    count2=q
    n=u16(b,count2)
    assert 1<=n<=1000
    q+=2
    pairs=[]
    for _ in range(n):
        end,kind,o,hs=relation(b,q,code,2)
        assert end==q+107 and o==29 and b[end:end+4]==MINUS
        pairs.append([q,end+4,kind])
        q=end+4
    return first,second,count1,singles,count2,pairs,q


def main(root,maps):
    counts=Counter()
    ranges=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        counts['files']+=1
        if code<10000:
            continue
        for st in f['streams']:
            if st['type']!='Config-N-ResolvedFeatures':
                continue
            b=st['data']
            for m in re.finditer(re.escape(ANGLE),b):
                a,p=m.span()
                counts['angleDeclarations']+=1
                try:
                    first,second,c1,axis,c2,pairs,end=read_group(b,code,a,p)
                except (AssertionError, ValueError, IndexError, struct.error, UnicodeError):
                    continue
                source,check,axis_stats=measured(
                    b,code,a,[(r[4],r[5]) for r in (first,second)],
                    [(k,slot) for _,_,k,slot in axis])
                counts['completeGroups']+=1
                counts['angles']+=2
                counts['singleRelations']+=len(axis)
                counts['pairRelations']+=len(pairs)
                counts['bytes']+=end-a+2
                counts['anglesAgree']+=sum(x is not None and x[-1]<=1e-12 for x in check)
                counts.update(axis_stats)
                ranges.append([d,code,st['id'],a-2,a,p,first,second,c1,axis,c2,pairs,
                               end,source,check,axis_stats])
    return dict(counts=counts,ranges=sorted(ranges))


if __name__=='__main__':
    print(json.dumps(main(*map(Path,sys.argv[1:])),sort_keys=True,indent=2))
