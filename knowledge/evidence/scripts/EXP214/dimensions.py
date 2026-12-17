"""EXP-214. Check sketch dimension values against their saved endpoint slots."""
import bisect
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
for version in (183,191,192):
    sys.path.insert(0,str(BASE/f'EXP{version}'))
from arrays import arrays,inputs,u16,u32
from manager import string
from virtual import recover

CLASS=re.compile(rb'\xff\xff\x01\x00([\x08-\x13])\x00'
                 rb'(sg(?:PntPnt(?:Hor|Vert)?Dist|LLDist|PntLineDist|CircleDim|AnglDim))')
NAME=re.compile(r'D[0-9]+')
TOL=1e-9  # metres


def object_tag(b,p):
    tag=u16(b,p)
    if tag==65535:
        n=u16(b,p+4)
        assert u16(b,p+2)==1 and 3<n<=64, 'class declaration'
        return p+6+n,tag,b[p+6:p+6+n].decode('ascii')
    assert tag>=0x8000, 'untyped object reference'
    return p+2,tag,None


def dimension(b,a,code,kind,allow_other_names=False):
    assert u32(b,a)==0, 'object word'
    p,_,name=object_tag(b,a+4)
    assert name in (None,'moLengthParameter_c','moAngleParameter_c'), 'parameter class'
    if allow_other_names and u16(b,p)==0:
        q,label=p+2,''
    else:
        assert u16(b,p)>=0x8000 and b.startswith(b'\xff\xfe\xff',p+2), 'parameter name node'
        q,label=string(b,p+2)
        if allow_other_names:
            assert len(label)<=128 and '\0' not in label, 'parameter name length'
        else:
            assert NAME.fullmatch(label), 'not a Dn name'
    assert b[q+8:q+12]==b'\xff'*4, 'parameter sentinel'
    at=q+(22 if code>=10000 else 18 if code>=7000 else 14)
    value=struct.unpack_from('<d',b,at)[0]
    assert math.isfinite(value), 'nonfinite value'
    t=at+8
    o=t+(21 if code<10000 else 23 if code<18000 else 24)
    typ,number,flag=struct.unpack_from('<IHH',b,o)
    assert 0<typ<=100 and number==2 and flag in (0,1), 'handle pair header'
    p=o+(14 if code<10000 else 12)
    slots=[]
    for j in range(number):
        if u16(b,p)==0 and kind=='sgAnglDim':
            slots.append((0,None))
            p+=2
            continue
        p,tag,handle=object_tag(b,p)
        if handle=='sgEntHandle' or b.startswith(bytes.fromhex('7f77feffffffffff'),p):
            assert j==1, 'empty entity handle order'
            slots.append((tag,None))
            p+=12
        else:
            assert b[p+2:p+6]==b'\xff'*4, 'handle sentinel'
            slots.append((tag,u16(b,p)))
            p+=10 if code>=7000 else 6
    return at,o,p,label,typ,flag,value,slots


def measure(b,r,kind,slots):
    _,_,points,lines,arcs,_=r
    xy=[struct.unpack_from('<dd',b,p[3]+2) for p in points]
    u,v=[x[1] for x in slots]

    def edge(group,i):
        if i is None or i>=len(group):
            return None
        x,y=struct.unpack_from('<HH',b,group[i][3])
        if max(x,y)>=len(xy):
            return None
        return xy[x],xy[y]

    def point(i):
        return xy[i] if i is not None and i<len(xy) else None

    def line_distance(p,e):
        if p is None or e is None:
            return None
        (x,y),(z,w)=e
        dx,dy=z-x,w-y
        length=math.hypot(dx,dy)
        if length<=TOL:
            return None
        return abs((p[0]-x)*dy-(p[1]-y)*dx)/length

    if kind=='sgCircleDim':
        e=edge(arcs,u)
        if e is None:
            return None
        c=point(u16(b,arcs[u][2]))
        if c is None:
            return None
        d1,d2=(math.dist(t,c) for t in e)
        return d1 if d1>TOL and abs(d1-d2)<=TOL else None
    if kind in ('sgPntPntDist','sgPntPntHorDist','sgPntPntVertDist'):
        a,z=point(u),point(v)
        if a is None or z is None:
            return None
        if kind=='sgPntPntHorDist':
            return abs(a[0]-z[0])
        if kind=='sgPntPntVertDist':
            return abs(a[1]-z[1])
        return math.dist(a,z)
    if kind=='sgPntLineDist':
        return line_distance(point(u),edge(lines,v))
    if kind=='sgLLDist':
        a,b2=edge(lines,u),edge(lines,v)
        if a is None or b2 is None:
            return None
        d1,d2=(line_distance(t,b2) for t in a)
        return d1 if d1 is not None and d2 is not None and abs(d1-d2)<=TOL else None
    return None


def main(root,maps,dest):
    seen=set()
    counts=defaultdict(Counter)
    by_code=defaultdict(Counter)
    circle=defaultdict(Counter)
    errors=Counter()
    repeats=defaultdict(Counter)
    spans=[]
    rows=[]
    for f in inputs(root,maps):
        sha,code=f['sha'],f['version']
        if sha in seen:
            continue
        seen.add(sha)
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            hits=[m for m in CLASS.finditer(b) if len(m[2])==m[1][0]]
            if not hits:
                continue
            found=list(arrays(b,code))
            additional,_=recover(b,code,found)
            sketches=sorted([*found,*(r for r,_,_ in additional)],key=lambda r:r[1])
            ends=[r[1] for r in sketches]
            for hit in hits:
                kind=hit[2].decode('ascii')
                g=counts[kind]
                g['declarations']+=1
                by_code[code]['declarations']+=1
                try:
                    at,o,end,label,typ,flag,value,slots=dimension(b,hit.end(),code,kind)
                except (AssertionError,struct.error,UnicodeError,IndexError) as e:
                    errors[code,kind,type(e).__name__,str(e)]+=1
                    continue
                g['read']+=1
                by_code[code]['read']+=1
                spans.append([sha,s['id'],hit.start(),hit.end(),at,o,end,kind,typ,flag])
                i=bisect.bisect_left(ends,hit.start())-1
                if i<0:
                    continue
                result=measure(b,sketches[i],kind,slots)
                if result is None:
                    continue
                metre=result*(2 if typ==15 else 1) if kind=='sgCircleDim' else result
                if kind=='sgCircleDim' and typ not in (3,15):
                    g['otherCircleType']+=1
                    continue
                match=abs(abs(value)-metre)<=TOL
                g[f'comparable{flag}']+=1
                g[f'matches{flag}']+=match
                if kind=='sgCircleDim':
                    c=circle[f'{typ}/{flag}']
                    c['checked']+=1
                    c['matchesRadius']+=abs(abs(value)-result)<=TOL
                    c['matchesDiameter']+=abs(abs(value)-2*result)<=TOL
                    continue
                if code<10000:
                    continue
                end_of_sketch=sketches[i+1][0] if i+1<len(sketches) else len(b)
                p=end+34
                # Compare adjacent repeat-tag rows. The declared class of a repeat need not be known.
                for _ in range(20):
                    try:
                        assert p<end_of_sketch and 0x8000<=u16(b,p)<65535
                        at2,o2,end2,label2,typ2,flag2,val2,slots2=dimension(b,p+2,code,kind)
                        assert end2<=end_of_sketch and label2==label
                    except (AssertionError,struct.error,UnicodeError,IndexError):
                        break
                    if slots2==slots and typ2==typ:
                        eq2=abs(abs(val2)-metre)<=TOL
                        rg=repeats[kind]
                        rg[f'pair{flag}{flag2}']+=1
                        rg[f'pairsMatch{flag}{flag2}:{int(match)}{int(eq2)}']+=1
                        rows.append([sha,s['id'],hit.start(),p,kind,label,flag,flag2,at,at2,
                                     value,val2,metre,match,eq2])
                    p=end2+34
    raw=json.dumps(dict(ranges=sorted(spans),pairs=sorted(rows)),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(counts=counts,errors=[[k,n] for k,n in sorted(errors.items())],
                          circles=circle,repeats=repeats,bySaveCode=by_code,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
