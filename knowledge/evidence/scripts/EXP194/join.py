"""EXP-194. Apply the new range annotations to the original three-level atlas."""
import gzip
import hashlib
import json
import lzma
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{i}') for i in (183, 191, 192)]
from arrays import arrays, inputs
from manager import manager
from virtual import recover

PATCH = defaultdict(list)


def read(n,name='ranges'):
    folder=BASE/f'EXP{n}'
    xz=n==186
    suffix='.json.xz' if xz else '.json.gz'
    raw=(lzma if xz else gzip).decompress((folder/(name+suffix)).read_bytes())
    info=json.loads((folder/'counts.json').read_text())
    assert hashlib.sha256(raw).hexdigest()==info[name+'SHA256']
    return json.loads(raw)


def add(key, a, z, label, exp, covered='outside'):
    assert a<=z
    if a<z:
        PATCH[key].append([a,z,label,exp,covered])


def splines():
    for d,i,a,kind,h,p,z,*more in read(187):
        suffix=kind
        if kind=='extraArray' and more[0]==0xffffffff:
            suffix='extraValuesUnknown'
        add((d,i,None),p,z,'spline.'+suffix,187)


def external():
    for d,i,a,p,z,tags,comp,name,stamp in read(188):
        key=(d,i,None)
        for x,y,kind,_ in tags:
            add(key,x,y,'external.'+kind,188,'sketch.object')
        if stamp:
            x,end,_,_,_=stamp
            add(key,x,end,'external.marker',188,'sketch.object')
            add(key,end,end+4,'external.zeroWord',188,'sketch.object')
            add(key,end+4,end+8,'external.versionWord',188,'sketch.object')
        add(key,name,z,'external.name',188,'sketch.object')


def display():
    for d,i,j,bodies,rec,data in read(190):
        key=(d,i,j)
        for a,z,*_ in bodies:
            add(key,a,z,'display.bodyPrefix',190)
        for a,q,p,*_ in rec:
            add(key,q,p,'display.faceTag',190)
            add(key,p,p+8,'display.faceCounts',190)
        for a,z,p,q in data:
            add(key,a,z,'display.bounds',190)
            if p is not None:
                add(key,p,q,'display.auxiliaryArrays',190)


def config_headers():
    for d,i,_,tail,n,rows,*_ in read(191):
        key=(d,i,None)
        add(key,0,49,'configuration.header',191)
        last=49
        for a,q,z,*_ in rows:
            add(key,last,a,'configuration.rowTag',191)
            add(key,a,q,'configuration.row',191)
            opts=min(z,q+4)
            add(key,q,opts,'configuration.flags',191)
            add(key,opts,z,'configuration.rowTrailerUnknown',191)
            last=z
        assert last==tail
        add(key,tail,n,'configuration.finalTrailerUnknown',191)


def sketch(key, a, z, points, lines, arcs):
    p=a+4
    add(key,a,p,'recovered.pointCount',192)
    for line, label in [(points,'point'),(lines,'line'),(arcs,'arc')]:
        if label!='point':
            end=p+(6 if label=='line' else 12)
            add(key,p,end,'recovered.'+label+'Count',192)
            p=end
        for kind,start,end,data,tail,*_ in line:
            obj=start+(45 if label=='point' else 43)
            assert start==p and start<obj<tail<data<end
            add(key,start,obj,'recovered.'+label+'Header',192)
            add(key,obj,tail,'recovered.externalUnknown' if tail-obj!=2 else 'recovered.null',192)
            add(key,tail,data,'recovered.'+label+'Attributes',192)
            if label=='arc':
                end+=20
            if kind=='x':
                add(key,data,data+28,'recovered.sharpPoint',192)
                add(key,data+28,data+32,'recovered.sharpWordUnknown',192)
                add(key,data+32,data+64,'recovered.sharpReferencePoints',192)
                add(key,data+64,end,'recovered.sharpTailUnknown',192)
            else:
                add(key,data,end,'recovered.'+label+'Data',192)
            p=end
    assert p==z


def geometry(root,maps):
    expected={(d,i,a):z for d,i,a,z,*_ in read(192)}
    for f in inputs(root,maps):
        d,code=f['sha'][:8],f['version']
        for s in f['streams']:
            b,i=s['data'],s['id']
            key=(d,i,None)
            if s['type']=='CMgr':
                for a,_,z,*_ in manager(b):
                    add(key,a,z,'configuration.namedNode',191)
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            if not any(x==d and y==i for x,y,_ in expected):
                continue
            rr,_=recover(b,code,list(arrays(b,code)))
            for (a,z,pts,lines,arcs,_),*_ in rr:
                assert expected.pop((d,i,a))==z
                sketch(key,a,z,pts,lines,arcs)
    assert not expected
    for d,i,_,a,z,*_ in read(193):
        add((d,i,None),a,z,'relations.group',193)


def merge(rows, delta, n):
    out=[]
    items=iter(sorted(delta))
    item=next(items,None)
    previous=0
    for old in rows:
        a,z,k,*rest=old
        assert a==previous and a<z<=n
        previous=z
        while item and item[0]<z:
            p,q,label,_,prior=item
            assert a<=p<q<=z and prior==k, (item,old)
            if p>a:
                out.append([a,p,k,*rest])
            out.append([p,q,label])
            a=q
            item=next(items,None)
        if a<z:
            out.append([a,z,k,*rest])
    assert previous==n and not item
    assert sum(z-a for a,z,*_ in out)==n
    return out


def write(path, value):
    raw=json.dumps(value,separators=(',',':')).encode()
    path.write_bytes(lzma.compress(raw,preset=5))
    return hashlib.sha256(raw).hexdigest()


def main(root,maps,target):
    splines()
    external()
    display()
    config_headers()
    geometry(root,maps)
    delta=[[d,i,j,sorted(rows)] for (d,i,j),rows in sorted(
        PATCH.items(),key=lambda kv:(kv[0][0],kv[0][1],-1 if kv[0][2] is None else kv[0][2]))]
    assigned=defaultdict(Counter)
    for (d,i,j),ranges in PATCH.items():
        category='expanded' if j is not None else 'extracted'
        for a,z,label,exp,prior in ranges:
            assigned[exp][category if prior=='outside' else prior]+=z-a
    atlas=read(186,'atlas')
    ledger={(d,i):r for d,i,r in read(186,'ledger')}
    outside=defaultdict(Counter)
    unknown=Counter()
    totals=Counter(files=len(atlas),streams=len(ledger))
    for sha,(code,container,n,physical,streams) in atlas.items():
        d=sha[:8]
        totals['physical']+=n
        for i,(kind,size,parts) in enumerate(streams):
            totals['extracted']+=size
            raw=merge(ledger[d,i],PATCH.pop((d,i,None),[]),size)
            for a,z,label,*_ in raw:
                if label=='outside':
                    outside['extracted'][kind]+=z-a
                if label.lower().endswith('unknown') or label=='sketch.object':
                    unknown[label]+=z-a
            for j,part in enumerate(parts):
                amount=part[4]
                totals['expanded']+=amount
                v=merge(part[-1],PATCH.pop((d,i,j),[]),amount)
                for a,z,k,*_ in v:
                    if k=='outside':
                        outside['expanded'][kind]+=z-a
    assert not PATCH
    result=dict(byExperiment=assigned,remaining=outside,
                remainingBytes={k:sum(v.values()) for k,v in outside.items()},
                namedUnknownBytes=unknown,totals=totals,
                deltaSHA256=write(target,delta))
    print(json.dumps(result,sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
