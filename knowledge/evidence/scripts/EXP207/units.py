"""EXP-207. Follow the counted user-unit records across save layouts."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
for n in (170,183):
    sys.path.insert(0,str(BASE/f'EXP{n}'))
from arrays import inputs,u16,u32

UNITS=b'\xff\xff\x01\x00\x0e\x00moUnitsTable_c'
COMP=b'\xff\xff\x01\x00\x11\x00moUnitComponent_c'
VIEW=b'\xff\xff\x01\x00\x08\x00moView_c'
CURVE=b'\xff\xff\x01\x00\x13\x00gcCurvatureObject_c'
SCAN=re.compile(rb'\xff\xff\x01\x00([\x0d-\x28])\x00(mo[A-Za-z_0-9]+Units_c)')
TWO={'moAngleUserUnits_c','moUnitSysUnits_c','moForceUnits_c','moPowerUnits_c',
     'moEnergyUnits_c','moTimeUnits_c'}


def base_info(b,p,width):
    code,flag,step,decimals,next_word=struct.unpack_from('<IIdII',b,p)
    return [code,flag,step,decimals]


def length(b,p,width,stop,depth=0,typed=None):
    assert depth<3 and p+width+2<=stop
    row=[p,p+width,base_info(b,p,width),'length']
    p+=width+2
    detail=[row]
    if width!=36:
        t=u16(b,p)
        p+=2
        if t:
            assert t>=0x8000 and t<0xffff
            if typed is not None:
                assert t==typed
            p,extra=length(b,p,width,stop,depth+1,t)
            detail+=extra
    return p,detail


def density(b,p,width,stop):
    row=[p,p+width,base_info(b,p,width),'density']
    p+=width
    if width==36:
        return p,[row]
    flag=b[p+4]
    p+=5
    detail=[row]
    assert flag in (0,1)
    if flag:
        t=u16(b,p)
        assert 0x8000<=t<0xffff
        p,new=length(b,p+2,width,stop,typed=t)
        detail+=new
    assert stop-p in ({0,6} if width==62 else {0})
    return stop,detail


def follow(b,z,code):
    if b.startswith(COMP,z):
        return 'newComponent'
    if (u16(b,z)>=0x8000 and u16(b,z+2)==2 and b.startswith(CURVE,z+14)):
        return 'componentByTag'
    if code<=3400 and b.startswith(VIEW,z+6):
        return 'earlyView'
    raise ValueError('unknown follower')


def table(b,code):
    assert b.count(UNITS)==1
    at=b.index(UNITS)
    q=at+len(UNITS)
    n=u16(b,q)
    assert n in (5,12,16,17)
    q+=2
    found=[]
    for m in SCAN.finditer(b,q,min(q+4500,len(b))):
        if len(m[2])==m[1][0]:
            found.append(m)
            if len(found)==n:
                break
    assert len(found)==n and found[0].start()==q
    assert [m[2] for m in found[:3]]==[b'moLengthUserUnits_c',b'moAngleUserUnits_c',b'moNumberUserUnits_c']
    width=found[2].start()-found[1].end()-2
    assert width in (36,44,48,62)
    p=found[-1].end()+width+(4 if found[-1][2]==b'moPercentUserUnits_c' else 0)
    follower=follow(b,p,code)
    tags=[]
    slots=[]
    for i,m in enumerate(found):
        a=m.start();z=m.end()
        stop=found[i+1].start() if i+1<n else p
        name=m[2].decode('ascii')
        if name=='moLengthUserUnits_c':
            end,detail=length(b,z,width,stop)
        elif name=='moDensityUnits_c':
            end,detail=density(b,z,width,stop)
        else:
            extra=2 if name in TWO else 4 if name=='moPercentUserUnits_c' else 0
            end=z+width+extra
            detail=[[z,z+width,base_info(b,z,width),name]]
        assert end==stop,(name,end-z,stop-z)
        tags.append([a,z,name])
        slots.extend(detail)
    return [at,q,p,width,follower,tags,slots]


def main(root,maps,out):
    totals=Counter()
    layouts=defaultdict(Counter)
    codes=defaultdict(Counter)
    failures=[]
    found=[]
    seen=set()
    for f in inputs(root,maps):
        sha=f['sha']
        if sha in seen:
            continue
        seen.add(sha)
        c=f['version']
        for s in f['streams']:
            if s['type']!='Config-N':
                continue
            b=s['data']
            try:
                row=table(b,c)
            except (AssertionError,ValueError,IndexError,struct.error) as e:
                failures.append([sha,s['id'],c,str(e)])
                continue
            at,q,p,w,follower,tags,slots=row
            layouts[w][str(len(tags))]+=1
            totals['tables']+=1
            totals['declaredUnitSlots']+=len(tags)
            totals['nestedUnits']+=len(slots)-len(tags)
            totals['bytes']+=p-at
            totals[follower]+=1
            for a,z,values,name in slots:
                codes[name][values[0]]+=1
            found.append([sha,s['id'],*row])
    raw=json.dumps(found,separators=(',',':')).encode()
    out.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(files=len(seen),totals=totals,layouts=layouts,codes=codes,
                          failures=failures,rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
