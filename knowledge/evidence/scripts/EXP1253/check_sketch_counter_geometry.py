"""Compare the counter slots with saved point, line and arc IDs."""
from bisect import bisect_left
from collections import Counter,defaultdict
import json
from pathlib import Path
import re
import struct
import sys

from check_sketch_plane_continuations import (
    BAD, DUMP, EARLY, EMPTY, REF, SETTINGS, SHIFTS, candidates, features_tag, inputs,
    load, planes, safe_arrays, short, typed_plane, u16, u32, xml,
)

MARKER=re.compile(re.escape(EMPTY+SETTINGS))
DECL=re.compile(re.escape(REF))
COMPONENT_START=b'\x02\x00\x00\x00'

def poses(b,code,lw,known):
    if known is not None:
        for p,q in known:
            value=typed_plane(b,p,code,lw,q)
            if value is not None:
                yield p,value[0]
        return
    known_short=set()
    result={}
    for m in DECL.finditer(b):
        p=m.start(); value=typed_plane(b,p,code,lw)
        if value is not None:
            result[p]=value[0]
            known_short.add(b[m.end():m.end()+2])
    for tag in known_short:
        for m in re.finditer(re.escape(tag+COMPONENT_START),b):
            p=m.start()-2
            if p in result or p<2 or not short(u16(b,p)):
                continue
            value=typed_plane(b,p,code,lw)
            if value is not None:
                result[p]=value[0]
    yield from sorted(result.items())

def read_ids(b,sketch):
    _,_,points,lines,arcs,_=sketch
    ids=tuple(tuple(struct.unpack_from('<i',b,r[1]+off)[0] for r in rows)
              for rows,off in ((points,6),(lines,4),(arcs,4)))
    ls,rs=ids[1:]
    serial=tuple(u32(b,r[1]) for group in (lines,arcs) for r in group)
    return ids,serial

def main(root,maps,out,mode):
    original=mode=='original'
    excluded={h[:8] for h in load(DUMP/'EXP186'/'atlas.json.xz')}
    known=defaultdict(list)
    if original:
        for h,i,a,p,q,*_ in load(DUMP/'EXP225'/'ranges.json.gz'):
            known[h,i].append((a,q))
    keys={h for h,_ in known}
    counts=Counter(); codes=defaultdict(Counter); rows=[]
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if c not in EARLY or (original and h not in keys) or (not original and h[:8] in excluded):
            continue
        light={}
        for s in f['streams']:
            if s['type']=='Config-N-LWDATA':
                try: light[s['name'].split('-')[1]]=planes(s,c)
                except BAD: continue
        streams={s['type']:s for s in f['streams']}
        kw=streams.get('KeyWords') or streams.get('KeyWords__ZLB')
        K={(int(x.get('id')),x.get('Name')):x.tag for x in xml(kw) if x.get('id') and x.get('Name')}
        for s in f['streams']:
            i,b=s['id'],s['data']
            if s['type']!='Config-N-ResolvedFeatures' or original and (h,i) not in known:
                continue
            lw=light.get(s['name'].split('-')[1],{})
            if not lw:
                continue
            pp=list(poses(b,c,lw,known[h,i] if original else None))
            if not pp:
                continue
            A=safe_arrays(b,c)
            sketch_starts=[a for a,*_ in A]
            try: nodes=sorted((a,j,K[j,n]) for a,_,j,n in candidates(b,features_tag(b)) if (j,n) in K)
            except BAD: continue
            feature_starts=[v[0] for v in nodes]
            for z,pid in pp:
                u=bisect_left(feature_starts,z)-1
                if u<0 or nodes[u][2]!='Sketch':
                    continue
                feature,fid,_=nodes[u]
                a0,a1=bisect_left(sketch_starts,feature),bisect_left(sketch_starts,z)
                if a1-a0!=1:
                    continue
                sk=A[a0]
                ids,serial=read_ids(b,sk)
                if tuple(map(len,ids))==(1,0,0):
                    continue
                counts['ordinarySketches']+=1
                marks=list(MARKER.finditer(b,sk[1],z))
                if len(marks)!=1:
                    counts['unboundedEmptyCString']+=1
                    continue
                p=marks[0].start(); d,v,_=EARLY[c]; a=p-d; x=a+v+4
                if a<sk[1] or not short(u16(b,a+14)) or u16(b,a+16):
                    counts['unboundedList']+=1
                    continue
                expected=tuple(max((n for n in slot if n>0),default=0)+1 for slot in ids)
                observed=struct.unpack_from('<4I',b,x)
                signed_roll=tuple(sum(n<0 for n in slot) for slot in ids)
                valid=tuple(any(n>0 for n in slot) for slot in ids)
                for C in (counts,codes[c]):
                    C['boundedComparisons']+=1
                    C['word0EqualsMaxCurvePPlus1']+=bool(serial) and observed[0]==max((v for v in serial if v<0x80000000),default=0)+1
                    C['word0EqualsPositiveCurveCountPlus1']+=observed[0]==1+sum(n>0 for slot in ids[1:] for n in slot)
                    C['word0EqualsTotalCurveCountPlus1']+=observed[0]==1+len(serial)
                    for j,form in enumerate(('point','line','arc')):
                        if not valid[j]:
                            continue
                        C[form+'WithPositiveIds']+=1
                        C[form+'MatchesFixedWord']+=observed[j+1]==expected[j]
                        C[form+'WordAtLeastMaxPlus1']+=observed[j+1]>=expected[j]
                        C[form+'AlternativeWord']+=observed[(j+2)%4]==expected[j]
                        C[form+'ShiftedBytes']+=sum(u32(b,x+(j+1)*4+dd)==expected[j] for dd in SHIFTS)
                rows.append(dict(file=h[:8],stream=i,code=c,sketch=fid,sketchArray=sk[0],scalarStart=x,plane=z,observed=observed,
                                 expected=expected,counts=list(map(len,ids)),negativeIds=signed_roll,
                                 varied=valid,curveSerialMax=max((v for v in serial if v<0x80000000),default=0)))
    rows.sort(key=lambda r:(r['file'],r['stream'],r['scalarStart']))
    out.write_text(json.dumps(dict(counts=counts,byCode=codes,rows=rows),
                              sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(counts,sort_keys=True))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:4]),sys.argv[4])
