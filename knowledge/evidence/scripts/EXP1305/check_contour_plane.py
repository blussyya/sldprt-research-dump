"""Compare the two saved contour triples with the separately indexed sketch plane."""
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
sys.path[:0]=[str(BASE/f'EXP{x}') for x in (183,225)]
from arrays import inputs
from placements import planes

THRESHOLD=1e-9
ANGLE=1e-12
SHIFTS=(-4,-2,2,4)
VEC=struct.Struct('<3d')
FIXED=bytes(25)+struct.pack('<d',1.)+bytes(31)+b'\x01'+bytes(15)


def norm(v):
    return math.hypot(*v)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def near(a,b,t):
    return math.dist(a,b)<=t


def read(b,at,T,R,N):
    point,normal=VEC.unpack_from(b,at),VEC.unpack_from(b,at+24)
    if not all(math.isfinite(x) and abs(x)<=100 for x in (*point,*normal)):
        return None
    residual=tuple(dot(row,point)+z for row,z in zip(zip(*R),T))
    return point,normal,residual,near(normal,N,ANGLE)


def main(root,maps,src,out):
    W=defaultdict(list)
    for q in json.loads(lzma.decompress(src.read_bytes()))['rows']:
        W[q['file'],q['stream']].append(q)
    counts=defaultdict(Counter)
    rows=[]
    for f in inputs(root,maps):
        code=f['version']
        S={q['name']:q for q in f['streams']}
        for name,s in S.items():
            G=W.pop((f['sha'],s['id']),())
            if not G:
                continue
            l=S.get(name.replace('ResolvedFeatures','LWDATA'))
            try:
                refs=planes(l,code) if l else {}
            except (AssertionError,IndexError,struct.error,UnicodeError):
                refs={}
            C=counts[code]
            b=s['data']
            for q in G:
                p,A=q['pose'],q['anchor']
                assert p==A+184 and b[p]==1
                R=[VEC.unpack_from(b,p+1+24*j) for j in range(3)]
                T=VEC.unpack_from(b,p+73)
                N=tuple(zip(*R))[2]
                V=read(b,A+56,T,R,N)
                assert V is not None
                x,n,u,normal=V
                test=abs(u[2])<=THRESHOLD
                atOrigin=norm(u)<=THRESHOLD
                finiteUnit=abs(norm(n)-1)<=ANGLE
                alternate=near(n,tuple(-v for v in N),ANGLE)
                ref=[j for j,(origin,normal0,M,inv) in refs.items()
                     if near(n,normal0,ANGLE) and abs(dot(sub(x,origin),normal0))<=THRESHOLD]
                asShift=[]
                for j in SHIFTS:
                    v0=read(b,A+56+j,T,R,N)
                    if v0 is None:
                        asShift.append(False)
                        continue
                    _,n0,u0,same=v0
                    asShift.append(bool((same or near(n0,tuple(-v for v in N),ANGLE)) and abs(u0[2])<=THRESHOLD))
                wrongPlane=abs(u[0])<=THRESHOLD
                noTranslation=abs(dot(N,x))<=THRESHOLD
                nonzero=norm(x)>THRESHOLD
                normalOrOpposite=normal or alternate
                fixed=b[A+104:p]==FIXED
                gap=bool(q['matchingPlanes'])
                C.update(record=1,unit=int(finiteUnit),signedNormal=int(normal),opposite=int(alternate),
                         sameOrigin=int(atOrigin and normalOrOpposite),onPlane=int(test and normalOrOpposite),
                         oppositeOnPlane=int(test and alternate),
                         nonoriginOnPlane=int(test and normalOrOpposite and not atOrigin),pointNonzero=int(nonzero),
                         normalButOffPlane=int(normal and not test),normalNonzeroOnPlane=int(normal and test and nonzero),
                         shiftControl=sum(asShift),fixed=int(fixed),
                         shiftedFixed=sum(b[A+104+d:p+d]==FIXED for d in SHIFTS),
                         onU=int(test and normalOrOpposite and not atOrigin and abs(u[1])<=THRESHOLD),
                         onV=int(test and normalOrOpposite and not atOrigin and abs(u[0])<=THRESHOLD),sameAxisAtReferencePlane=int(bool(ref)),
                         independentRefMatchedConfiguration=int(gap and any(j in q['matchingPlanes'] for j in ref)),
                         xAxisControl=int(normal and test and wrongPlane),
                         omittedTranslationControl=int(normal and test and noTranslation),
                         omittedTranslationDistinguishing=int(normal and test and not noTranslation))
                rows.append(dict(file=f['sha'],stream=s['id'],code=code,anchor=A,pose=p,onPlane=test,
                   normal=normal,origin=atOrigin,fixed=fixed,nonzero=nonzero,opposite=alternate,
                   shiftControl=asShift,referencePlaneCount=len(ref),referenceScoped=gap,
                   referenceScopeMatch=any(j in q['matchingPlanes']for j in ref),withoutTranslation=noTranslation))
    assert not W
    d=dict(counts=sum(counts.values(),Counter()),byCode=counts,rows=sorted(rows,key=lambda q:(q['file'],q['stream'],q['pose'])))
    out.write_text(json.dumps(d,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(d['counts'],sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
