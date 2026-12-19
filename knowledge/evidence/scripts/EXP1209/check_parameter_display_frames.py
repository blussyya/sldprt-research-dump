from collections import Counter, defaultdict
import json
import lzma
from math import hypot, isfinite
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent
S=BASE/"research"/"knowledge"/"evidence"/"scripts"
for base in (S,*BASE.parents):
    if (base/"EXP183"/"arrays.py").exists():
        S=base
        break
sys.path[:0]=[str(S/f"EXP{n}") for n in (183,271,336)]
from arrays import inputs
from display_handle_repeats import strings
from post_favourite_settings import IDENTITY

WIDTH_0 = 113
WIDTH_1 = 115
EPS = 1e-12
T = 1e-9


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def neg(a):
    return tuple(-x for x in a)


def sub(a,b):
    return tuple(x-y for x,y in zip(a,b))


def mat(a,b,c):
    if not all(map(isfinite,(*a,*b,*c))):
        return None
    err=max(abs(hypot(*p)-1) for p in (a,b,c))
    err=max(err,*(abs(dot(u,v))for u,v in ((a,b),(b,c),(a,c))))
    determinant=dot(a,cross(b,c))
    if err<=EPS and abs(abs(determinant)-1)<=EPS:
        return err,determinant


def decode(b,p):
    U=struct.unpack_from("<13d",b,p)
    A=(U[:3],U[3:6],U[6:9])
    q=mat(*A)
    return (*q,A,U[9:12],U[-1]) if q is not None else None


def known(x, scale):
    return all(isfinite(y)and abs(y)<=scale for y in x)


def read_anchors(path, original):
    if original:
        for h,c,i,k,a,z,l,r,_ in json.loads(lzma.decompress(path.read_bytes())):
            if k=="Config-N-ResolvedFeatures" and (l,r)==("parameter.scalarF64","parameterDisplayTail.fourCStrings"):
                yield h[:8],i,a,z
    else:
        for h,i,code,a,z,n,*_ in json.loads(lzma.decompress(path.read_bytes()))["rows"]:
            yield h[:8],i,a+8,z


def main(root,maps,source,original):
    anchors=defaultdict(set)
    for h,i,a,z in read_anchors(source,original):
        anchors[h,i].add((a,z))
    counts=Counter()
    C=defaultdict(Counter)
    rows=[]
    for f in inputs(root,maps):
        h,c=f["sha"],f["version"]
        for s in f["streams"]:
            for a,z in sorted(anchors.pop((h[:8],s["id"]),())):
                b=s["data"]
                counts["anchors"]+=1
                if not (t:=strings(b,z)):
                    continue
                widths=[n for n in (282,310) if b[t[-1]+n+80:t[-1]+n+152]==IDENTITY]
                if len(widths)!=1:continue
                counts["tailIdentity"]+=1
                fit=[]
                for n in (WIDTH_0,WIDTH_1):
                    if z-a<n:continue
                    m=decode(b,z-n)
                    if m is None or m[-1]!=1 or not known(m[-2],100):continue
                    fit.append((n,m))
                if not fit:continue
                if len(fit)>1:
                    counts["competingFrames"]+=1;continue
                n,(err,det,A,P,scale)=fit[0]
                p=z-n
                F=tuple(map(tuple,zip(*A)))
                shift=sum((m:=decode(b,p+j)) is not None and m[-1]==1 for j in (-4,-2,2,4) if a<=p+j)
                X=struct.unpack_from("<3d",b,t[-1])
                Z=struct.unpack_from("<3d",b,t[-1]+194) if widths[0]==310 else (0,0,0)
                def same_axis(V):
                    if abs(hypot(*V)-1)>EPS:return False
                    return any(min(hypot(*sub(V,r)),hypot(*sub(V,neg(r))))<=EPS for r in A)
                def same_column(V):
                    if abs(hypot(*V)-1)>EPS:return False
                    return any(min(hypot(*sub(V,r)),hypot(*sub(V,neg(r))))<=EPS for r in F)
                noncardinal=any(1e-12<abs(x)<1-1e-12 for a in A for x in a)
                r=dict(file=h,code=c,stream=s["id"],end=z,start=p,stringsEnd=t[-1],fromStrings=n,width=z-a,
                       orthogonalResidual=err,negativeDeterminant=det<0,shiftControlMatches=shift,
                       zeroTranslation=not any(P),finiteTranslation=known(P,100),
                       noncardinal=noncardinal,sameXAxisRows=same_axis(X),sameXAxisColumns=same_column(X),
                       sameOtherAxisRows=same_axis(Z),sameOtherAxisColumns=same_column(Z),
                       bothAxesUsable=abs(hypot(*X)-1)<=EPS and abs(hypot(*Z)-1)<=EPS)
                rows.append(r)
                for C0 in (counts,C[c]):
                    C0["matched"]+=1
                    for k,v in r.items():
                        if isinstance(v,bool) and v:C0[k]+=1
                    C0["width"+str(n)]+=1
                    C0["shiftControls"]+=shift
    assert not anchors, len(anchors)
    print(json.dumps(dict(counts=counts,byCode=C,rows=sorted(rows,key=lambda r:(r["file"],r["stream"],r["start"]))),
                     sort_keys=True,separators=(",",":")))


if __name__=="__main__":
    main(*map(Path,sys.argv[1:4]),sys.argv[4]=="original")
