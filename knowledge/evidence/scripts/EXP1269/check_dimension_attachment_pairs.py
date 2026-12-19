"""Compare two archived dimension points with their scalar and display frame."""
from collections import Counter,defaultdict
import json
import lzma
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP183'))
from arrays import inputs

XYZ=struct.Struct('<3d')
D=struct.Struct('<d')
SHIFT=(-4,-2,2,4)
M=1e-9


def local(t,R,p,transposed=True):
    axis=(tuple(zip(*R)) if transposed else R)
    return tuple(sum(v*x for v,x in zip(row,p))+k for row,k in zip(axis,t))


def check(b,p,z,v,shift=0):
    pts=[XYZ.unpack_from(b,p+j+shift) for j in (0,24)]
    if not all(math.isfinite(x) and abs(x)<=100 for point in pts for x in point):
        return None
    R=[XYZ.unpack_from(b,z+j)for j in (0,24,48)]
    t=XYZ.unpack_from(b,z+72)
    X,Y=[local(t,R,x)for x in pts]
    nullPlane=max(abs(X[2]),abs(Y[2]))
    length=math.dist(*pts)
    projected=[abs(abs(x-y)-v)for x,y in zip(X,Y)]
    return dict(plane=nullPlane,origin=math.hypot(*X),lengthResidual=abs(length-v),
                localAxisResidual=min(projected[:2]),localAxis=projected.index(min(projected[:2])),
                rawSeparation=length,wrongRowPlane=max(abs(local(t,R,x,False)[2])for x in pts)),pts


def main(fixtures,maps,source,out,private=None):
    J=json.loads(lzma.decompress(source.read_bytes()))['rows']
    T=defaultdict(list)
    for r in J:T[r['file'],r['stream']].append(r)
    counts=defaultdict(Counter)
    outRows=[]
    coords=[]
    for f in inputs(fixtures,maps):
        h,c=f['sha'],f['version']
        for s in f['streams']:
            b,i=s['data'],s['id']
            for r in T.pop((h,i),()):
                z=r['start'];a=r['end']-r['width'];w=z-a
                mode='length' if w in (148,149) else 'short' if w in (100,101) else None
                if not mode:
                    counts['other']['frame']+=1
                    continue
                L=counts[mode]
                L['candidate']+=1
                p=z-5-(120 if mode=='length' else 72)
                if p-a not in (23,24) or b[z-3:z]!=b'\x01\x00\x01':
                    L['unframed']+=1
                    continue
                v=abs(D.unpack_from(b,a-8)[0])
                if not math.isfinite(v) or v>10:
                    L['badScalar']+=1
                    continue
                result=check(b,p,z,v)
                if not result:
                    continue
                q,pts=result
                L['pointPair']+=1
                L['positiveScalar']+=v>M
                L['bothCoplanar']+=q['plane']<=M
                L['rowsAlsoCoplanar']+=q['wrongRowPlane']<=M
                L['firstPointIsLocalOrigin']+=q['origin']<=M
                L['samePoint']+=q['rawSeparation']<=M
                L['separationIsScalar']+=q['lengthResidual']<=M and v>M
                L['localProjectionIsScalar']+=q['localAxisResidual']<=M and v>M
                L['originPlaneSeparation']+=q['plane']<=M and q['origin']<=M and q['lengthResidual']<=M and v>M
                shifts=[]
                for d in SHIFT:
                    q0=check(b,p,z,v,d)
                    shifts.append(bool(q0 and q0[0]['plane']<=M and q0[0]['lengthResidual']<=M and v>M))
                L['shiftedLengthAndPlane']+=sum(shifts)
                a1=dict(file=h,stream=i,code=c,mode=mode,left=a,frame=z,at=p,
                        positiveScalar=v>M,usesLengthFrame=mode=='length',
                        matchesLength=q['lengthResidual']<=M and v>M,shifted=shifts,
                        coplanar=q['plane']<=M,origin=q['origin']<=M,
                        localAxisMatch=q['localAxisResidual']<=M and v>M,
                        localAxis=q['localAxis'],rowsAlsoCoplanar=q['wrongRowPlane']<=M,
                        coincident=q['rawSeparation']<=M)
                outRows.append(a1)
                if private is not None and mode=='length' and (source.name.startswith('original') or int(h[:2],16)<16):
                    coords.append([h,i,c,p,z,pts,v])
    assert not T
    out.write_text(json.dumps(dict(counts=counts,rows=sorted(outRows,key=lambda r:(r['file'],r['stream'],r['at']))),
                              sort_keys=True,separators=(',',':'))+'\n')
    if private is not None:
        private.write_text(json.dumps(sorted(coords),separators=(',',':'))+'\n')
    print(counts)

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
