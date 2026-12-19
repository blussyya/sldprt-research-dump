"""Compare the indexed plane bounds and marker point with the saved rectangle."""
from collections import Counter,defaultdict
import json
import lzma
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,225)]
from arrays import inputs
from placements import XH,LW,string,u16,u32,transpose

I=(1.,0.,0.,0.,1.,0.,0.,0.,1.)


def rectangles(s,c):
    b=s['data'];p=92
    assert b.startswith(XH,p)
    p,_=string(b,p+len(XH))
    p+=40 if c>=11000 else 28
    n=u16(b,p);p+=2;result={}
    for j in range(n):
        if j==0:
            assert b.startswith(LW,p)
            p+=len(LW)
        else:
            assert 0x8000<=u16(b,p)<0xffff
            p+=2
        p,klass=string(b,p);p,_=string(b,p)
        assert klass=='moRefPlane_c'
        ident=u32(b,p)
        assert ident not in result
        result[ident]=b[p+264:p+296]
        p,_=string(b,p+296)
    return result


def dot(R,P,t):
    return tuple(sum(R[3*i+j]*P[j] for j in range(3))+t[i] for i in range(3))


def main(root,maps,source,out):
    Q=defaultdict(list)
    for r in json.loads(lzma.decompress(source.read_bytes()) if source.suffix=='.xz' else source.read_bytes())['rows']:
        if r['bitOriginAndNormal'] and r['bitRotationAndTranslation']:
            Q[r['file'],r['stream']].append(r)
    result=[];counts=Counter();by=defaultdict(Counter)
    for f in inputs(root,maps):
        ss={s['name']:s for s in f['streams']}
        for s in f['streams']:
            wanted=Q.pop((f['sha'],s['id']),())
            if not wanted:
                continue
            b=s['data']; lw=rectangles(ss[s['name'].replace('-ResolvedFeatures','-LWDATA')],f['version'])
            for r in wanted:
                p,e,c,k,lit=(r[key] for key in ('at','poseEnd','code','flag','literal'))
                a=p-(40 if c>=17000 else 36)-18*int(lit); m=p+49
                R=struct.unpack_from('<9d',b,m) if k else I
                t=struct.unpack_from('<3d',b,m+72*k)
                q=struct.unpack_from('<3d',b,a)
                box=b[e+1:e+33]; B=struct.unpack('<4d',box)
                local=dot(transpose(R),q,t)
                valid=all(math.isfinite(x) for x in (*B,*local)) and abs(local[2])<=1e-9
                exact=box==lw[r['plane']]
                expected=(B[1],B[2],0.)
                res=math.dist(local,expected)
                w,h=B[0]-B[1],B[2]-B[3]
                matches=[(i,j) for i in (-1,0,1) for j in (-1,0,1)
                         if math.dist(local,(B[1]+i*5*w/11,B[2]+j*5*h/11,0.))<=1e-9]
                half=[(i,j) for i in (-1,0,1) for j in (-1,0,1)
                      if math.dist(local,(B[1]+i*w/2,B[2]+j*h/2,0.))<=1e-9]
                shift=0
                for d in (-4,-2,2,4):
                    y=struct.unpack_from('<3d',b,a+d)
                    shift+=math.dist(dot(transpose(R),y,t),expected)<=1e-9
                for C in (counts,by[c]):
                    C['rows']+=1;C['exactLwLimits']+=exact;C['onPlane']+=valid
                    C['firstSlotCorner']+=res<=1e-9;C['standardLimitOrder']+=w>0 and h>0
                    C['zeroSeparator']+=not b[e];C['gridFiveElevenths']+=bool(matches)
                    C['gridOneHalf']+=bool(half);C['shiftedCorner']+=shift
                result.append(dict(file=r['file'],stream=r['stream'],code=c,plane=r['plane'],
                                   left=r['left'],end=r['end'],point=a,limits=e+1,
                                   exactLimits=exact,cornerResidual=res,planeResidual=abs(local[2]),
                                   zeroSeparator=not b[e],standardLimitOrder=w>0 and h>0,
                                   fiveElevenths=matches,oneHalf=half,shifted=shift,flag=k))
    assert not Q
    result.sort(key=lambda r:(r['file'],r['stream'],r['point']))
    out.write_text(json.dumps(dict(counts=counts,byCode=by,rows=result),separators=(',',':'))+'\n')
    print(counts);print('worst plane residual',max((r['planeResidual'] for r in result),default=0))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
