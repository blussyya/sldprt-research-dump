"""EXP-349. Recover angular display settings from a copied numeric parameter."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (271,346)]
from angular_display_parameter import DISPLAY,HANDLE,ANGLE,PARAM,angle_value
from display_handle_repeats import FIXED,WIDTH,bounds,inputs,short,strings,u32

DNAME=re.compile(rb'\xff\xfe\xff[\x02-\x08]D\x00[0-9]\x00')


def template(root,maps):
    t=defaultdict(set)
    for f in inputs(root,maps):
        c=f['version']
        if c not in FIXED:
            continue
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            for m in re.finditer(re.escape(DISPLAY),b):
                q=m.end()
                if bounds(b,q,c):
                    t[c].add(b[q:q+32])
    return t


def tag(b,p,decl):
    a=p-len(decl)
    if a>=0 and b.startswith(decl,a):
        yield a,True
    if p>=2 and short(b,p-2):
        yield p-2,False


def main(root,maps,tr,tm,prior,dest):
    tmp=template(tr,tm)
    prev={(r[0],r[1],r[3]) for r in json.loads(gzip.decompress(prior.read_bytes()))}
    out=[]
    by=defaultdict(Counter)
    for f in inputs(root,maps):
        d,c=f['sha'],f['version']
        if c not in FIXED:
            continue
        width=(289 if c<9000 else 293 if c==9000 else 299)-len(ANGLE)-4-len(PARAM)
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b,i=s['data'],s['id']
            ct=by[c]
            seen={}
            for hit in DNAME.finditer(b):
                p=hit.start()-2
                r=angle_value(b,p,c)
                if r is None:
                    continue
                name,v=r
                raw=b[v:v+8]
                if not struct.unpack('<d',raw)[0]:
                    continue
                tails=[]
                for w in (width,width-72):
                    tx=strings(b,p+w)
                    if tx is None:
                        continue
                    x=tx[-1]+298
                    if b[x:x+8]==raw:
                        tails.append([tx,x])
                if len(tails)!=1:
                    continue
                ct['copiedValueSuffixes']+=1
                opts=[]
                for parm, parm_lit in tag(b,p,PARAM):
                    if parm<4 or u32(b,parm-4)!=1:
                        continue
                    for a,angle_lit in tag(b,parm-4,ANGLE):
                        h_end=a-(WIDTH[c]-12)
                        if h_end<0:
                            continue
                        for h,handle_lit in tag(b,h_end,HANDLE):
                            for n in range(65):
                                body=h-FIXED[c]-n*4
                                if body<2 or u32(b,body+151)!=n or b[body:body+32] not in tmp[c]:
                                    continue
                                for start,disp_lit in tag(b,body,DISPLAY):
                                    opts.append([start,body,h,h_end,a,parm,p,name,v,
                                                 [disp_lit,handle_lit,angle_lit,parm_lit],tails[0]])
                if len(opts)!=1:
                    ct['noUniqueSettings']+=1
                    continue
                r=opts[0]
                if (d,i,r[0]) in prev:
                    ct['alreadyChecked']+=1
                    continue
                ct['shiftedDuplicateMatches']+=sum(
                    b[tails[0][1]+j:tails[0][1]+8+j]==raw for j in (-2,2))
                ct['allShortTags']+=not any(r[-2])
                ct['containsLiteralAngleOrParameter']+=any(r[-2][-2:])
                if r[0] in seen:
                    ct['secondParameterForSameSettings']+=1
                    continue
                ct['newFrames']+=1
                ct['shorterStringShape']+=tails[0][0][0]==p+width-72
                seen[r[0]]=r
            out.extend([d,i,c,*r] for r in seen.values())
    raw=json.dumps(sorted(out),separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(raw,mtime=0))
    total=Counter()
    for c in by.values():
        total.update(c)
    print(json.dumps(dict(totals=total,byCode=by,rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2,sort_keys=True))


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
