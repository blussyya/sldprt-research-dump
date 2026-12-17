"""EXP-236. Read display body property prefixes and check names and counts."""
import gzip
import hashlib
import json
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP225'))
from placements import inputs, declare, string
sys.path.insert(0,str(BASE/'EXP170'))
from names import candidates, features_tag

PROP=declare('uoBodyPropInfo_c')
BODY=declare('uoTempBodyTessData_c')


def prefix(b,a):
    p=a+len(PROP)
    seq=[]
    repeat=None
    for j in range(10000):
        marker,kind=struct.unpack_from('<II',b,p+2)
        assert marker==1 and kind in (3,6),'prefix words'
        x=struct.unpack_from('<I',b,p+18)[0]
        seq.append([p,p+18,p+22])
        p+=22
        if not x:
            break
        assert x==j+2,'ordinal before repeat'
        w=struct.unpack_from('<H',b,p)[0]
        assert 0x8000<=w<0xffff,'repeat not a class reference'
        if repeat is None:
            repeat=w
        assert w==repeat,'repeat class changes'
        p+=2
    else:
        raise AssertionError('no final property prefix')
    z=p
    name=None
    if b.startswith(b'\xff\xfe\xff',p):
        z,name=string(b,p)
        assert name.isprintable(),'name'
    return seq,p,z,name


def style(b,z):
    a=z+(4 if struct.unpack_from('<I',b,z)[0]==0 else 0)
    assert struct.unpack_from('<II',b,a)==(1,0xffffffff)
    q=a+8
    assert 0x8000<=struct.unpack_from('<H',b,q)[0]<0xffff
    p=q+2
    s,name=string(b,p+12)
    t,label=string(b,s)
    assert not name or name.isprintable()
    assert not label or label.isprintable()
    assert all(math.isfinite(x) and abs(x)<=1e4 for x in struct.unpack_from('<4d',b,t))
    return a,q,p,s,t,t+32


def main(root,maps,dest):
    seen=set()
    by=defaultdict(Counter)
    total=Counter()
    fail=[]
    counts=Counter()
    ranges=[]
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        if d in seen:
            continue
        seen.add(d)
        names=set()
        for s in f['streams']:
            if s['type']=='Config-N-ResolvedFeatures':
                b=s['data']
                names.update(n for _,_,_,n in candidates(b,features_tag(b)))
        for s in f['streams']:
            if s['type']!='DisplayLists':
                continue
            i,b=s['id'],s['data']
            a=b.find(PROP)
            if a<0:
                continue
            assert b.count(PROP)==1
            g=by[code]
            g['declarations']+=1
            try:
                seq,p,z,name=prefix(b,a)
            except (AssertionError,IndexError,struct.error,ValueError) as e:
                fail.append([d[:8],i,code,a,str(e)])
                continue
            g['prefixesRead']+=1
            g['named']+=name is not None
            g['sameNameInFeatureIndex']+=name in names
            g['propertyRows']+=len(seq)
            g['streamsWithRepeat']+=len(seq)>1
            g['repeatRows']+=len(seq)-1
            t=b.find(BODY)
            display=struct.unpack_from('<H',b,t-2)[0] if t>=2 else None
            if display is not None:
                g['savedBodyCountCompared']+=1
                g['sameRowAndBodyCount']+=display==len(seq)
                counts[display,len(seq)]+=1
            try:
                fields=style(b,z)
                g['appearancePrefix']+=1
            except (AssertionError,IndexError,struct.error,ValueError):
                fields=None
            ranges.append([d,i,a,seq,p,z,fields,display])
    for g in by.values():
        total.update(g)
    raw=json.dumps(sorted(ranges),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    countPairs=[[a,b,n] for (a,b),n in sorted(counts.items())]
    print(json.dumps(dict(counts=total,bySaveCode=by,savedBodiesAndRows=countPairs,
                          failures=fail,rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
