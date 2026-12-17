"""EXP-197. Read ellipse arcs after a variable-length external sketch reference."""
import gzip
import hashlib
import json
import math
import struct
import sys
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
for n in (183,184,188):
    sys.path.insert(0,str(BASE/f'EXP{n}'))
from arrays import arrays, candidates, inputs, u16, u32
from later import PATTERN, extra
from references import archive

METRES = 1e-9
UNITLESS = 1e-9


def axis(b,end,data,xy):
    c,i,j,k,l,rest=struct.unpack_from('<6H',b,end)
    e,f=struct.unpack_from('<HH',b,data)
    if max(c,i,j,k,l,e,f)>=len(xy):
        return None
    a,m,n,s,t=[xy[u] for u in (c,i,j,k,l)]
    mid=max(math.dist(a,tuple((x+y)/2 for x,y in zip(p,q))) for p,q in ((m,s),(n,t)))
    v=tuple(x-y for x,y in zip(m,a))
    w=tuple(x-y for x,y in zip(n,a))
    u2=sum(x*x for x in v)
    w2=sum(x*x for x in w)
    if not u2 or not w2:
        return None
    skew=abs(sum(x*y for x,y in zip(v,w)))/math.sqrt(u2*w2)
    err=0
    for index in (e,f):
        h=tuple(x-y for x,y in zip(xy[index],a))
        err=max(err,abs((sum(x*y for x,y in zip(h,v))/u2)**2+
                        (sum(x*y for x,y in zip(h,w))/w2)**2-1))
    return mid,skew,err,(c,i,j,k,l),[e,f]


def walk(b,z,code,xy):
    stop=min(len(b)-148,z+16000)
    n = u16(b,z-2)
    if not 0<n<500:
        return
    marks=[m.start() for m in PATTERN.finditer(b,z+12,stop)][:n+1]
    if len(marks)<n or marks[0]!=z+12:
        return
    p=z+4
    for j,m in enumerate(marks[:n]):
        if m!=p+8 or b[m+4] not in (1,3):
            return
        limit=marks[j+1] if j+1<len(marks) else stop
        choices=[]
        for row in candidates(b,m,limit,code):
            label,a,end,data,tail,_=row
            if label!='s' or end+12>limit or j+1<n and end+20!=limit:
                continue
            answer=axis(b,end,data,xy)
            if u32(b,tail)&1:
                answer=None
            ref=m+35
            try:
                tags=archive(b,ref,tail) if u16(b,ref) else None
            except (AssertionError, UnicodeError, IndexError, struct.error):
                continue
            if tags is None and tail!=ref+2:
                continue
            choices.append((a,end+12,data,tail,ref,tags,answer))
        if len(choices)!=1:
            return
        row,=choices
        yield row
        p=row[1]


def main(root,maps,dest):
    by_code={}
    results=[]
    seen=set()
    totals=Counter()
    maxima=Counter()
    for f in inputs(root,maps):
        sha,code=f['sha'],f['version']
        if sha in seen:
            continue
        seen.add(sha)
        stats=by_code.setdefault(code,Counter())
        for stream in f['streams']:
            if stream['type']!='Config-N-ResolvedFeatures':
                continue
            i,b=stream['id'],stream['data']
            for a,z,pts,ln,ar,_ in arrays(b,code):
                if not PATTERN.match(b,z+12):
                    continue
                stats['candidateArrays']+=1
                xy=[struct.unpack_from('<dd',b,r[3]+2) for r in pts]
                rows=list(walk(b,z,code,xy))
                if len(rows)!=u16(b,z-2):
                    stats['notRecovered']+=1
                    continue
                stats['ellipseArrays']+=1
                try:
                    old=extra(b,z,code)
                    assert [(p,n-12) for p,n,*_ in rows]==[(a,z) for _,a,z,*_ in old]
                except (AssertionError, struct.error, IndexError):
                    stats['arraysWithVariableWidth']+=1
                if any(n-p!=104 for p,n,*_ in rows) and not ar:
                    uses=Counter()
                    for _,_,_,pos,fl,_ in ln:
                        if not u32(b,fl)&1:
                            uses.update(struct.unpack_from('<HH',b,pos))
                    for _,_,_,_,_,_,test in rows:
                        if test:
                            uses.update([*test[3],*test[4]])
                    stats['localPointUseChecks']+=len(pts)
                    stats['localPointUseMatches']+=sum(uses[j]==u16(b,r[3]+20)
                                                        for j,r in enumerate(pts))
                for p,n,data,tail,ref,tags,test in rows:
                    stats["ellipses"]+=1
                    stats["bytes"]+=n-p
                    stats["withExternal"]+=bool(tags)
                    stats["flagged"]+=bool(u32(b,tail)&1)
                    if u32(b,tail)&1:
                        results.append([sha,i,a,p,n,data,tail,ref,[],None,[]])
                        continue
                    assert test is not None, (sha,i,p)
                    mid,skew,shape,slots,ends=test
                    assert mid<=METRES and max(skew,shape)<=UNITLESS, (sha,i,p)
                    maxima['midpointMetres']=max(maxima['midpointMetres'],mid)
                    maxima['normalisedAxisDot']=max(maxima['normalisedAxisDot'],skew)
                    maxima['normalisedEndpointError']=max(maxima['normalisedEndpointError'],shape)
                    stats['endpointNotAxis']+=sum(x not in slots[1:] for x in ends)
                    wrong=axis(b,n-10,data,xy)
                    stats['endNotOnEllipseAfterAxisShift']+=wrong is None or wrong[2]>UNITLESS
                    centre,x,y,j,k=slots
                    points=[[slot,*xy[slot]] for slot in [*slots,*ends]]
                    named=[] if tags is None else tags[0]
                    suffix=None if tags is None else tags[2]
                    results.append([sha,i,a,p,n,data,tail,ref,named,suffix,points])
    for c in by_code.values():
        totals.update(c)
    body=json.dumps(results,separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(body,mtime=0))
    print(json.dumps(dict(files=len(seen),byCode=by_code,totals=totals,maxima=maxima,
                          rangesSHA256=hashlib.sha256(body).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
