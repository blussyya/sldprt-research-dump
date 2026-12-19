"""Check the longer old dimension points and the scalar next to their earlier boundary."""
from collections import Counter, defaultdict
import json
import lzma
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
if not (BASE/'EXP183').is_dir():
    BASE=Path('research/knowledge/evidence/scripts').resolve()
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (1209,1269,183)]
from arrays import inputs
from check_dimension_attachment_pairs import check
from check_parameter_display_frames import dot

D=struct.Struct('<d')
NANOMETER=1e-9
SHIFTS=(-4,-2,2,4)


def main(fixtures,maps,source,out):
    J=json.loads(lzma.decompress(source.read_bytes()))['rows']
    T=defaultdict(list)
    for r in J:
        if r['width']-r['fromStrings']==150:
            T[r['file'],r['stream']].append(r)
    C=defaultdict(Counter)
    rows=[]
    for f in inputs(fixtures,maps):
        h,c=f['sha'],f['version']
        for s in f['streams']:
            b,i=s['data'],s['id']
            for r in T.pop((h,i),()):
                F=r['start']
                a=F-150
                p=F-125
                g=C[c]
                g['record']+=1
                if b[F-3:F]!=b'\x01\x00\x01':
                    continue
                v=abs(D.unpack_from(b,a-4)[0])
                if not math.isfinite(v) or v>10:
                    g['badScalar']+=1
                    continue
                src=check(b,p,F,v)
                if src is None:
                    g['badPoint']+=1
                    continue
                metrics,pts=src
                W=tuple(y-x for x,y in zip(pts[0],pts[1]))
                X=struct.unpack_from('<3d',b,F-51)
                Y=struct.unpack_from('<3d',b,F-27)
                if not all(math.isfinite(n)for n in (*X,*Y)):
                    continue
                pair=max(abs(math.hypot(*X)-1),abs(math.hypot(*Y)-1),abs(dot(X,Y)))<=1e-12
                g['unitPair']+=pair
                g['plane']+=metrics['plane']<=NANOMETER
                g['origin']+=metrics['origin']<=NANOMETER
                g['planeAndOrigin']+=max(metrics['plane'],metrics['origin'])<=NANOMETER
                positive=v>NANOMETER
                direct=positive and metrics['lengthResidual']<=NANOMETER
                first=positive and pair and abs(abs(dot(X,W))-v)<=NANOMETER
                second=positive and pair and abs(abs(dot(Y,W))-v)<=NANOMETER
                old=D.unpack_from(b,a-8)[0]
                g['positiveScalar']+=positive
                g['matchesLength']+=direct
                g['matchesFirstAxis']+=first
                g['matchesSecondAxis']+=second
                g['firstOnly']+=first and not direct and not second
                g['oldScalarOffsetPass']+=math.isfinite(old) and abs(old)>NANOMETER and (
                    abs(abs(old)-metrics['rawSeparation'])<=NANOMETER
                    or abs(abs(old)-abs(dot(X,W)))<=NANOMETER)
                g['zeroCoincident']+=not positive and metrics['rawSeparation']<=NANOMETER
                controls=[]
                for k in SHIFTS:
                    q=check(b,p+k,F,v)
                    w=abs(D.unpack_from(b,a-4+k)[0])
                    valid=bool(q and positive and q[0]['plane']<=NANOMETER and (
                        q[0]['lengthResidual']<=NANOMETER or abs(abs(dot(X,tuple(y-x for x,y in zip(*q[1]))))-v)<=NANOMETER))
                    scalar=math.isfinite(w) and w>NANOMETER and (
                        abs(w-metrics['rawSeparation'])<=NANOMETER or abs(w-abs(dot(X,W)))<=NANOMETER)
                    controls.append([valid,scalar])
                g['pointShiftPass']+=sum(v for v,_ in controls)
                g['scalarShiftPass']+=sum(v for _,v in controls)
                rows.append(dict(file=h,stream=i,code=c,at=p,frame=F,left=a+4,rawLeft=a,mode='wideLength',
                                 matchesLength=direct,firstAxis=first,secondAxis=second,
                                 coplanar=metrics['plane']<=NANOMETER,origin=metrics['origin']<=NANOMETER,
                                 positiveScalar=positive,unitPair=pair,coincident=metrics['rawSeparation']<=NANOMETER,
                                 shifted=controls))
    assert not T
    data=dict(counts=sum(C.values(),Counter()),byCode=C,rows=sorted(rows,key=lambda r:(r['file'],r['stream'],r['frame'])))
    out.write_text(json.dumps(data,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(dict(counts=data['counts'],byCode=C),sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
