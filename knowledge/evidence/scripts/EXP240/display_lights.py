"""EXP-240. Bound saved light lists and compare their fields across streams."""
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
sys.path.insert(0,str(BASE/'EXP225'))
from placements import inputs,declare,string

A=declare('moAmbientLight_c')
D=declare('moDirectionLight_c')
P=declare('moPointLight_c')
FOLLOW=declare('moVisualProperties_c')
VIEW=declare('moView_c')


def fields(b,p):
    intensity=struct.unpack_from('<3d',b,p)
    assert all(math.isfinite(x) and 0<=x<=1 for x in intensity),'intensity'
    q,n1=string(b,p+44)
    z,n2=string(b,q)
    assert (n1 or n2) and (not n1 or n1.isprintable()) and (not n2 or n2.isprintable()),'light names'
    return q,z


def list_rows(b,a):
    count=struct.unpack_from('<H',b,a-2)[0]
    assert 2<=count<=64,'light list count'
    p=a+len(A)
    q,z=fields(b,p)
    stop=b.find(D,z)
    width=stop-z
    assert width in (12,40),'ambient tail'
    r=[(a,p,q,z,stop,'ambient')]
    ref=None
    for i in range(1,count):
        start=stop
        kind='directional'
        if i==1:
            assert b.startswith(D,start)
            p=start+len(D)
        elif b.startswith(P,start):
            assert i==count-1 and width==40,'point light position'
            kind='point'
            p=start+len(P)
        else:
            want=struct.unpack_from('<H',b,start)[0]
            assert 0x8000<=want<0xffff and (ref is None or want==ref),'directional repeat class'
            ref=want
            p=start+2
        q,z=fields(b,p)
        stop=z+(92 if kind=='point' else 72 if width==40 else 36)
        assert stop<=len(b)
        r.append((start,p,q,z,stop,kind))
    assert b.startswith(FOLLOW,stop),'after light list'
    return r,width


def main(root,maps,dest):
    seen=set()
    by=defaultdict(Counter)
    out=[]
    misses=[]
    total=Counter()
    unique_blocks=set()
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        if d in seen:
            continue
        seen.add(d)
        cfg=[]
        for s in f['streams']:
            if s['type'] not in ('Definition','Config-N'):
                continue
            b=s['data']
            a=b.find(A);z=b.find(VIEW,a)
            if 0<=a<z:
                cfg.append((s['id'],a,b[a:z]))
        for s in f['streams']:
            if s['type']!='DisplayLists':
                continue
            i,b=s['id'],s['data']
            a=b.find(A)
            if a<0:
                continue
            g=by[code]
            g['streamsWithAmbient']+=1
            try:
                rr,width=list_rows(b,a)
            except (AssertionError,IndexError,struct.error,ValueError) as e:
                misses.append([d[:8],i,code,a,str(e)])
                continue
            g['completeLists']+=1
            g['compactLists']+=width==12
            g['rows']+=len(rr)
            g['listedBytes']+=rr[-1][4]-(a-2)
            chosen=[]
            for start,p,q,z,stop,kind in rr:
                g[kind]+=1
                checks=[]
                head=b[p:p+44]
                for ci,at,cfgbytes in cfg:
                    for m in re.finditer(re.escape(head),cfgbytes):
                        checks.append([ci,at+m.start(),at+m.end()])
                g['comparableRows']+=bool(cfg)
                g['copied44Bytes']+=bool(checks)
                g['copied44Unique']+=len(checks)==1
                g['copiedFirstName']+=any(f['streams'][ci]['data'][x:x+q-p]==b[p:q] for ci,x,_ in checks)
                if len(checks)==1:
                    ci,x,y=checks[0]
                    unique_blocks.add((d,ci,x,y))
                    keep=checks[0]
                else:
                    keep=None
                chosen.append([start,p,q,z,stop,kind,keep])
            out.append([d,i,a-2,a,chosen])
    for g in by.values():
        total.update(g)
    raw=json.dumps(sorted(out),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    print(json.dumps(dict(counts=total,bySaveCode=by,unread=misses,
                          uniqueCopiedConfigBytes=44*len(unique_blocks),
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
