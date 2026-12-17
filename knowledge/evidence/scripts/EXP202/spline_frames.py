"""EXP-202. Check spline endpoint outliers against their local Parasolid frames."""
import gzip
import hashlib
import json
import math
import struct
import subprocess
import sys
import zlib
from collections import Counter
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
for n in (183,184,187):
    sys.path.insert(0,str(BASE/f'EXP{n}'))
from arrays import arrays, inputs, u16, u32
from later import PATTERN, extra
from splines import evaluate, payload

METRES=1e-9


def unpack_curves(raw, reader):
    helper=Path(__file__).resolve().with_name('local_curve.js')
    return json.loads(subprocess.check_output(['node',str(helper),str(reader)],input=raw))


def misplaced(b,tt,next_at,parts):
    # Read the frame's outer size. The preceding word repeats its length plus one.
    results=[]
    for j,v in enumerate(parts):
        a,z=v['start'],v['end']
        if v['kind']!='plain' or not 0<a-tt<=64 or z+6!=next_at:
            continue
        if u32(b,a-5)!=z-a+1 or u16(b,z+4)!=16:
            continue
        results.append((j,v))
    return results


def main(root,maps,reader,dest):
    stats=Counter()
    seen=set()
    data=[]
    for f in inputs(root,maps):
        sha,c=f['sha'],f['version']
        if sha in seen:
            continue
        seen.add(sha)
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b=s['data']
            for a,z,pts,ln,ar,_ in arrays(b,c):
                if b[z:z+30]==bytes(30) or not PATTERN.match(b,z+20):
                    continue
                later=extra(b,z,c)
                if later[0][1]!=z+12:
                    continue
                for slot,(_,beg,end,pt,fl,_) in enumerate(later):
                    limit=later[slot+1][1] if slot+1<len(later) else len(b)
                    r=payload(b,end,limit,pts,False)
                    if not r or r[-1] is None:
                        continue
                    _,_,idx,_,curve=r
                    q,cv,stop,off,tt,degree,k,cp,mode,extra_scalars=curve
                    ref=[(*struct.unpack_from('<dd',b,pts[m][3]+2),0.) for m in (idx[0],idx[-1])]
                    coords=[evaluate(k,cp,degree,t) for t in (k[degree],k[-degree-1])]
                    dist=max(math.dist(x,y) for x,y in zip(ref,coords))
                    stats['rawChecked']+=1
                    stats['rawMiss']+=dist>METRES
                    adjacent=misplaced(b,tt,limit,s['parts'])
                    if not adjacent:
                        continue
                    assert len(adjacent)==1
                    j,frame=adjacent[0]
                    stats['frameHeaderMatch']+=1
                    raw=b''.join(zlib.decompress(b[x+8:y]) for x,y,*_ in frame['chunks'])
                    curves=unpack_curves(raw,reader)
                    same=[]
                    for node,d,n,vertices,mult,knots in curves:
                        if d!=degree or len(cp)!=n:
                            continue
                        a0,a1=vertices[:3],vertices[-3:]
                        err=max(math.dist(x,y) for x,y in zip(ref,(a0,a1)))
                        wrong=max(math.dist(x,y) for x,y in zip(ref,(a1,a0)))
                        if err<=METRES:
                            same.append([node,err,wrong,knots,mult])
                    stats['frameNoEndpointMatch']+=not same
                    if len(same)!=1:
                        continue
                    stats['oneFrameCurveMatch']+=1
                    stats['recoveredRawMiss']+=dist>METRES
                    stats['reversedFails']+=same[0][2]>METRES
                    data.append([sha,s['id'],a,slot,tt,frame['start'],frame['end'],j,dist,degree,same[0]])
    body=json.dumps(data,separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(body,mtime=0))
    print(json.dumps(dict(files=len(seen),counts=stats,observations=data,
                          rangesSHA256=hashlib.sha256(body).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
