"""EXP-192. Recover skipped sketch arrays, including virtual sharps."""
import gzip
import hashlib
import json
import lzma
import math
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{i}') for i in (183, 184, 185)]
from arrays import ONE, MINUS, arrays, candidates, inputs, u16, u32
from flags import gather

ATTR = re.compile(rb'\xff\xff(?:\x1f\x00[\x01\x03]|\x07\x00\x01).{8}\x00\x00\x80\xbf'
                  rb'.{14}\x00\x00\x80\xbf', re.S)
SHARP = bytes.fromhex('0b000000000000000000')
TOL = 1e-9  # metres


def point_segment_options(b, code):
    marks = [m.start() for m in ATTR.finditer(b)]
    opts = defaultdict(list)
    for m, z in zip(marks, marks[1:]+[len(b)-148]):
        for r in candidates(b,m,z,code):
            opts[r[1]].append(r)
        for one in ONE.finditer(b,m+48,z):
            if not u16(b,m+35) and one.start()!=m+48:
                break
            stop=one.end()
            p=stop+(8 if code>=11000 else 0)
            if p+68<=z and b[stop:p]==bytes(p-stop) and b[p+18:p+28]==SHARP:
                opts[m-10].append(['x',m-10,p+68,p,one.start()-11,[]])
    return opts


def walk(b, opts, start, count, kind):
    states=[(start,[])]
    for _ in range(count):
        new=[]
        for p, prev in states:
            for row in opts.get(p, []):
                end=row[2]
                if kind=='point':
                    if row[0] not in ('p','x') or u16(b,row[3])>=50:
                        continue
                else:
                    if row[0]!='s':
                        continue
                    if kind=='arc':
                        if b[end+2:end+18]!=MINUS*4:
                            continue
                        end+=20
                new.append((end,prev+[row]))
        if not new or len(new)>32:
            return []
        states=new
    return states


def line_distance(a,z,p):
    x,y=z[0]-a[0],z[1]-a[1]
    length=math.hypot(x,y)
    return abs(x*(p[1]-a[1])-y*(p[0]-a[0]))/length if length else math.dist(a,p)


def proof(b, code, row):
    a,z,pts,lines,arcs,_=row
    if z+30>len(b):
        return None
    try:
        entities=gather(b,z,code,lines,arcs)
    except (AssertionError, struct.error, IndexError):
        return None
    xy=[struct.unpack_from('<dd',b,p+2) for _,_,_,p,_,_ in pts]
    if not all(math.isfinite(x) and math.isfinite(y) for x,y in xy):
        return None
    c=Counter(points=len(pts),lines=len(lines),arcs=len(arcs),bytes=z-a,arrays=1)
    centre,uses=Counter(),Counter()
    slots=defaultdict(set)
    kept=[]
    for kind,h,word,l,r,ct,end in entities:
        c['later']+=kind in ('ellipse','later')
        if word&1:
            continue
        if max(l,r,ct or 0)>=len(pts):
            return None
        if kind=='line':
            kept.append((l,r))
        for j in (l,r):
            uses[j]+=1
            slots[j].add(h)
        if ct is not None:
            centre[ct]+=1
            uses[ct]+=1
        if kind=='arc' and l!=r:
            if abs(math.dist(xy[l],xy[ct])-math.dist(xy[r],xy[ct]))>TOL:
                return None
            c['arcRadii']+=1
    angular=[]
    for j,(kind,start,end,p,flags,handles) in enumerate(pts):
        want=u16(b,end-42) if kind=='p' else 0
        if want!=centre[j] or any(h not in slots[j] for h in handles) or u16(b,p+20)<uses[j]:
            return None
        c['handles']+=len(handles)
        if kind!='x':
            continue
        c['sharp']+=1
        u,v,w,t=struct.unpack_from('<4d',b,p+32)
        refs=[(u,v),(w,t)]
        tests=[]
        for ref in refs:
            if not all(map(math.isfinite,ref)) or math.dist(xy[j],ref)<=TOL:
                return None
            if not any(math.dist(ref,other)<=TOL for k,other in enumerate(xy) if k!=j):
                return None
            supports=[(l,r) for l,r in kept if math.dist(xy[l],xy[r])>TOL and
                      max(line_distance(xy[l],xy[r],ref),line_distance(xy[l],xy[r],xy[j]))<=TOL]
            if not supports:
                return None
            tests.append(supports)
        axes=[(x-xy[j][0],y-xy[j][1]) for x,y in refs]
        cross=abs(axes[0][0]*axes[1][1]-axes[0][1]*axes[1][0])
        sin=cross/(math.hypot(*axes[0])*math.hypot(*axes[1]))
        if sin<=1e-8:
            return None
        angular.append((p,sin,tests))
        c['endpoints']+=2
    return c,angular


def recover(b, code, base):
    tags={u16(b,a-2) for a,_,_,_,_,declared in base if not declared}
    if not tags:
        return [],[]
    assert len(tags)==1
    tag,=tags
    opts=point_segment_options(b,code)
    old={r[0] for r in base}
    accepted, pending=[],[]
    for m in re.finditer(re.escape(struct.pack('<H',tag)),b):
        a=m.start()+2
        if a in old or a+4>=len(b) or u16(b,a+2):
            continue
        n=u16(b,a)
        if not 0<n<8000 or a+4 not in opts:
            continue
        paths=[]
        for p,pts in walk(b,opts,a+4,n,'point'):
            if p+6>=len(b) or u16(b,p)>5000:
                continue
            for q,lines in walk(b,opts,p+6,u16(b,p),'line'):
                if q+12>=len(b) or b[q:q+6]!=bytes(6) or u16(b,q+6)>5000:
                    continue
                for z,arcs in walk(b,opts,q+12,u16(b,q+6),'arc'):
                    paths.append((a,z,pts,lines,arcs,False))
        good=[]
        for row in paths:
            data=proof(b,code,row)
            if data is not None:
                good.append((row,data))
        if len(good)==1:
            accepted.append((*good[0],len(paths)))
        else:
            pending.append([a,n,len(paths),len(good)])
    return accepted,pending


def run(root, maps, dest, original):
    by_code=defaultdict(Counter)
    pending, raw=[], []
    seen=set()
    ledger={(d,i):v for d,i,v in json.loads(lzma.decompress(
        (BASE/'EXP186/ledger.json.xz').read_bytes()))} if original else {}
    for f in inputs(root,maps):
        d,c=f['sha'][:8],f['version']
        if d in seen:
            continue
        seen.add(d)
        for stream in f['streams']:
            if stream['type']!='Config-N-ResolvedFeatures':
                continue
            i,b=stream['id'],stream['data']
            base=list(arrays(b,c))
            checked,p=recover(b,c,base)
            pending.extend([d,i,c,*r] for r in p)
            known=[(a,z) for a,z,*_ in base]
            for row,(stats,sharp),choices in checked:
                a,z,pts,lines,arcs,_=row
                assert not any(x<z and a<y for x,y in known)
                known.append((a,z))
                if original:
                    assert any(x<=a<z<=y and k=='outside' for x,y,k in ledger[d,i])
                by_code[c].update(stats)
                by_code[c]['ambiguousBeforeProof']+=choices>1
                by_code[c]['alternativePathsRejected']+=choices-1
                raw.append([d,i,a,z,len(pts),len(lines),len(arcs),sharp])
    data=json.dumps(raw,separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(data,mtime=0))
    print(json.dumps(dict(byCode=by_code,pending=pending,rangesSHA256=hashlib.sha256(data).hexdigest()),
                     sort_keys=True,indent=2))


if __name__=='__main__':
    root,maps,dest=map(Path,sys.argv[1:4])
    run(root,maps,dest,sys.argv[4]=='original')
