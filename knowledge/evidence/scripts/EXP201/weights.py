"""EXP-201. Compare sketch spline scalars with Parasolid NURBS vertex weights."""
import gzip
import hashlib
import json
import math
import struct
import subprocess
import sys
import tempfile
import zlib
from collections import Counter, defaultdict
from pathlib import Path

BASE=Path(__file__).resolve().parent.parent
for n in (183,184,187):
    sys.path.insert(0,str(BASE/f'EXP{n}'))
from arrays import arrays, inputs
from later import PATTERN,extra
from splines import payload

METRES=1e-9
UNIT=1e-12


def match(cp,ws,value):
    d,i,j,obj,degree,periodic,raw=value
    native=list(struct.iter_unpack('<dddd',struct.pack(f'<{len(raw)}d',*raw)))
    if len(native)!=len(ws) and (not periodic or abs(len(native)-len(ws))>2):
        return
    count=min(len(native),len(ws))
    if count<3:
        return
    for reverse, rows in ((False,native),(True,native[::-1])):
        for a in range(len(ws)-count+1):
            for z in range(len(rows)-count+1):
                u=rows[z:z+count]
                if not all(v[3]>0 for v in u):
                    continue
                weights=ws[a:a+count]
                denom=weights[0]
                ratio=u[0][3]/denom
                err=max(abs(v[3]-w*ratio) for v,w in zip(u,weights))
                if err>UNIT:
                    continue
                samples=cp[a:a+count]
                cart=[tuple(x/v[-1] for x in v[:3]) for v in u]
                homogeneous=[v[:3] for v in u]
                anchors=(0,count//3,2*count//3)
                diff=lambda points:max(abs(math.dist(samples[k],c)-math.dist(points[k],p))
                                        for k in anchors for c,p in zip(samples,points))
                shape=diff(cart)
                if shape>METRES:
                    continue
                bad=diff(homogeneous)
                shifted=weights[1:]+weights[:1]
                rotated=u[0][3]/shifted[0]
                rotate_err=max(abs(v[3]-w*rotated) for v,w in zip(u,shifted))
                yield [d,i,j,obj,reverse,a,z,count,err,shape,bad,rotate_err,ratio]


def sketch_curves(f,stats):
    for s in f['streams']:
        if s['type']!='Config-N-ResolvedFeatures':
            continue
        i,b=s['id'],s['data']
        for a,z,pts,ln,ar,_ in arrays(b,f['version']):
            if b[z:z+30]==bytes(30) or not PATTERN.match(b,z+20):
                continue
            later=extra(b,z,f['version'])
            if later[0][1]!=z+12:
                continue
            for h,(_,begin,end,point,flag,_) in enumerate(later):
                limit=later[h+1][1] if h+1<len(later) else len(b)
                curve=payload(b,end,limit,pts,False)
                if not curve or curve[-1] is None:
                    continue
                q,ctrl,stop,off,after,degree,knots,cp,mode,values=curve[-1]
                if mode!=0xffffffff:
                    continue
                stats['extraScalarRecords']+=1
                if all(v==1 for v in values):
                    continue
                stats['nonUnitRecords']+=1
                first=off+20
                assert first+8*len(values)==after
                yield [i,a,h,degree,cp,values,first,after]


def main(root,maps,reader,dest):
    stats=Counter()
    by_file={}
    seen=set()
    data=[]
    for f in inputs(root,maps):
        digest=f['sha']
        if digest in seen:
            continue
        seen.add(digest)
        rows=list(sketch_curves(f,stats))
        if not rows:
            continue
        with tempfile.TemporaryDirectory() as folder:
            paths=Path(folder)
            for rec in f['streams']:
                b=rec['data']
                for j,p in enumerate(rec['parts']):
                    if not p.get('chunks') or p['kind'] in ('deltas','opaque','display'):
                        continue
                    raw=b''.join(zlib.decompress(b[a+8:z]) for a,z,*_ in p['chunks'])
                    if raw.startswith(b'PS\0\0'):
                        (paths/f"{digest}-{rec['id']}-{j}.bin").write_bytes(raw)
            runner=Path(__file__).resolve().with_name('native_curves.js')
            native=json.loads(subprocess.check_output(['node',str(runner),str(paths),str(reader)]))
        by_file[digest]=c=Counter()
        c['rationalNativeCurves']=len(native)
        for i,a,h,degree,cp,ws,p,z in rows:
            c['tested']+=1
            found=[]
            for n in native:
                if n[4]==degree:
                    found.extend(match(cp,ws,n))
            if not found:
                c['unmatched']+=1
                continue
            found.sort(key=lambda v:(-v[7],v[9],v[8]))
            best=found[0]
            c['matched']+=1
            c['rawWeightExact']+=best[8]==0 and best[-1]==1
            c['rotatedWeightsRejected']+=best[-2]>UNIT
            c['ignoringHomogeneousDivisionRejected']+=best[-3]>METRES
            c['periodicClipped']+=best[7]<len(ws)
            c['nativeWeightsCompared']+=best[7]
            c['nativeRowMatches']+=len(found)
            c['allSketchWeightsCompared']+=best[7]==len(ws)
            c['candidateCountSimple']+=len(cp)<=4
            data.append([digest,i,a,h,p,z,len(ws),best,len(found)])
    body=json.dumps(data,separators=(',',':')).encode()
    dest.write_bytes(gzip.compress(body,mtime=0))
    print(json.dumps(dict(files=len(seen),stats=stats,byFile=by_file,
                          rangesSHA256=hashlib.sha256(body).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
