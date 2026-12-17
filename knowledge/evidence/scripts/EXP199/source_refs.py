"""EXP-199. Match an external sketch entity to its source feature and slot."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
for n in (170,183,184,188,192):
    sys.path.insert(0,str(BASE/f'EXP{n}'))
from arrays import arrays, inputs, u16, u32
from later import extra
from names import candidates, features_tag
from references import archive, tag
from virtual import recover

NUMBER=re.compile(r'([^@\d]+)(\d+)@(.+)')
ENTITY={
    'Point':'point','Punkt':'point','点':'point','點':'point','Точка':'point',
    'Line':'line','Ligne':'line','直线':'line','直線':'line','Линия':'line',
    'Arc':'arc','Arc de cercle':'arc','圆弧':'arc','圓弧':'arc','Дуга':'arc',
}


def body_width(code):
    if code<=10000:
        return 43
    if code==11000:
        return 67
    if code==12000:
        return 75
    return 79 if code<17000 else 83


def object_ranges(b,base,code):
    at=set()
    for a,z,pts,ln,ar,_ in base:
        try:
            later=extra(b,z,code) if b[z:z+30]!=bytes(30) else []
        except (AssertionError, IndexError, struct.error):
            later=[]
        for kind,start,end,data,tail,_ in [*pts,*ln,*ar,*later]:
            p=start+(45 if kind=='p' else 43)
            if p in at or not u16(b,p):
                continue
            at.add(p)
            try:
                tags,q,n,name,_=archive(b,p,tail)
            except (AssertionError, UnicodeError, IndexError, struct.error):
                continue
            yield p,tail,tags,q,n,name


def indexed_sketches(b,base,parts):
    names=defaultdict(set)
    target=defaultdict(list)
    for a,z,ident,name in parts:
        names[name].add(ident)
    for a,z,pts,ln,ar,_ in base:
        prior=next((q for q in reversed(parts) if q[1]<=a),None)
        if prior and a-prior[1]<=600:
            target[prior[2],prior[3]].append((pts,ln,ar))
    return names,target


def main(root,maps,dest,original):
    groups=defaultdict(Counter)
    fields=defaultdict(Counter)
    maxima=Counter()
    ranges=[]
    seen=set()
    reference=defaultdict(list)
    if original:
        src=BASE/'EXP188/ranges.json.gz'
        for d,i,a,p,z,tags,q,n,_ in json.loads(gzip.decompress(src.read_bytes())):
            reference[d,i].append((p,z,tags,q,n))
    for f in inputs(root,maps):
        d,code=f['sha'],f['version']
        if d in seen:
            continue
        seen.add(d)
        g=groups[code]
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            i,b=s['id'],s['data']
            base=list(arrays(b,code))
            stream=object_ranges(b,base,code) if not original else [
                (p,z,tags,q,n,b[n+4:z].decode('utf-16le'))
                for p,z,tags,q,n in reference[d[:8],i]]
            rows=list(stream)
            if not rows:
                continue
            new,_=recover(b,code,base)
            parts=list(candidates(b,features_tag(b)))
            by_name,sketches=indexed_sketches(b,sorted([*base,*[x[0] for x in new]]),parts)
            w=body_width(code)
            for p,z,tags,q,n,name in rows:
                g['sampled']+=1
                m=NUMBER.fullmatch(name)
                if not m:
                    continue
                family,num,owner=m.groups()
                g['namedEntity']+=1
                if owner not in by_name:
                    g['unmatchedName']+=1
                    continue
                x=q+w
                ident,stamp=struct.unpack_from('<II',b,x)
                ids=by_name[owner]
                g['comparableFeature']+=1
                for shift in (-4,-2,2,4):
                    g['featureShift%+d'%shift]+=u32(b,x+shift) in ids
                if ident not in ids:
                    g['featureMiss']+=1
                    continue
                end,info=tag(b,x+8,n)
                if info[2] not in ('class','wideClass','declaration') or u32(b,end+2)!=0xffffffff:
                    g['notHandle']+=1
                    continue
                idx=u16(b,end)
                g['featureMatch']+=1
                ranges.append([d,i,p,q,x,x+8,end,end+(10 if code>=7000 else 6),ident,idx])
                kind=ENTITY.get(family)
                options=sketches.get((ident,owner),[])
                if not kind or len(options)!=1:
                    g['noOneSourceArray']+=1
                    continue
                offset=6 if kind=='point' else 4
                listno={'point':0,'line':1,'arc':2}[kind]
                source=options[0][listno]
                if idx>=len(source) or kind=='point' and source[idx][0]!='p':
                    g['noSourceSlot']+=1
                    continue
                value=int(num)
                observed=u32(b,source[idx][1]+offset)
                k=fields[kind]
                k['checked']+=1
                k['slotPlusOne']+=idx+1==value
                k['entityID']+=observed==value
                k['entityIDPlusOne']+=observed+1==value
                k['nextSlot']+=idx+1<len(source) and u32(b,source[idx+1][1]+offset)==value
                if observed!=value:
                    maxima['namedIdMiss']+=1
                    ranges[-1].append([kind,value,observed])
    totals=Counter()
    for a in groups.values():
        totals.update(a)
    body=json.dumps(ranges,separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(body,mtime=0))
    print(json.dumps(dict(files=len(seen),groups=groups,totals=totals,entity=fields,
                          results=maxima,rangesSHA256=hashlib.sha256(body).hexdigest()),
                     sort_keys=True,indent=2))


if __name__=='__main__':
    root,maps,dest=map(Path,sys.argv[1:4])
    main(root,maps,dest,sys.argv[4]=='original')
