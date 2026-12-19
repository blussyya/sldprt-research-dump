"""Compare display-prefix orthogonal frames with saved reference planes and attachment axes."""
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{x}')for x in (183,225,271)]
from arrays import inputs
from placements import planes
from display_handle_repeats import strings

MAT=struct.Struct('<9d')
VEC=struct.Struct('<3d')
D=struct.Struct('<d')
BAD=(AssertionError,IndexError,KeyError,TypeError,UnicodeError,ValueError,struct.error)
I=(1,0,0,0,1,0,0,0,1)


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def axes(r):
    return (r[:3],r[3:6],r[6:])


def transpose(r):
    return tuple(r[j*3+i]for i in range(3)for j in range(3))


def finite(f):
    return all(math.isfinite(x)and abs(x)<1e5 for x in f)


def ortho(r):
    if not finite(r) or max(abs(x)for x in r)>1+1e-12:
        return
    A=axes(r)
    v=max(abs(dot(x,y)-float(i==j))for i,x in enumerate(A)for j,y in enumerate(A))
    if v<=1e-12:
        return v,dot(A[0],cross(A[1],A[2]))


def nonaxial(r):
    return sum(abs(x)>1e-8 for x in r)>1


def close(r,s,tol=1e-12):
    return max(abs(x-y)for x,y in zip(r,s))<=tol


def main(root,maps,prefixes):
    W=defaultdict(list)
    for a in json.loads(prefixes.read_text())['rows']:
        if a[8]:
            W[a[0],a[1]].append(a)
    C=Counter(); flags=defaultdict(Counter); rows=[]
    for f in inputs(root,maps):
        h=f['sha'][:8]
        if not any(k[0]==h for k in W):
            continue
        code=f['version']
        S={x['name']:x for x in f['streams']}
        for s in f['streams']:
            b=s['data'];i=s['id']
            if not (R:=W.pop((h,i),None)):
                continue
            l=S.get(s['name'].replace('-ResolvedFeatures','-LWDATA'))
            try:
                L=planes(l,code) if l else {}
            except BAD:
                L={}
            for r in R:
                a,z,n,form=r[3:7]
                p=z-113
                C['boundedTrailers']+=1
                if p<a+8:
                    continue
                F=flags[code,n]
                F['tested']+=1
                if not (q:=ortho(MAT.unpack_from(b,p))):
                    continue
                err,sign=q
                t=VEC.unpack_from(b,z-41)
                C['orthogonal']+=1
                C['negativeDet']+=sign<0
                C['finiteFollowingTriple']+=finite(t)
                C['nonzeroFollowingTriple']+=finite(t)and any(abs(x)>1e-10 for x in t)
                C['shiftedMatrix']+=any(ortho(MAT.unpack_from(b,p+d))for d in (-4,-2,2,4))
                F['orthogonal']+=1
                F['nonzeroFollowingTriple']+=any(abs(x)>1e-10 for x in t)
                A=MAT.unpack_from(b,p)
                substantial=any(nonaxial(x)for x in axes(A))
                C['obliqueMatrix']+=substantial
                if L:
                    C['hasReferencePlanes']+=1
                    C['hasReferencePlanesOblique']+=substantial
                matches=[]
                for ident,(origin,normal,rot,inv)in L.items():
                    for label,m in [('stored',rot),('transpose',transpose(rot))]:
                        if not close(A,m):
                            continue
                        matches.append([ident,label,math.dist(t,origin)<=1e-9,math.dist(t,inv)<=1e-9])
                if matches:
                    C['matchesReferencePlane']+=1
                    C['matchesReferencePlaneOblique']+=substantial
                    C['matrixAndOrigin']+=any(x[2]for x in matches)
                    C['matrixAndInverseOffset']+=any(x[3]for x in matches)
                    C['nonzeroTripleAndReferencePose']+=any(abs(x)>1e-10 for x in t)and any(x[2]or x[3]for x in matches)
                Q=strings(b,z);end=Q[-1]
                attachment=None
                control={}
                for off in (0,194) if form==310 else (0,):
                    axis=VEC.unpack_from(b,end+off)
                    if not finite(axis)or abs(math.hypot(*axis)-1)>1e-12:
                        continue
                    oblique=nonaxial(axis)
                    C['checkedPostAxis'+str(off)]+=1
                    C['checkedObliquePostAxis'+str(off)]+=oblique
                    hit=[(mode,j,sg) for mode,m in [('rows',A),('columns',transpose(A))]
                         for j,v in enumerate(axes(m))for sg in (1,-1)
                         if close(tuple(sg*x for x in v),axis)]
                    C['matchedPostAxis'+str(off)]+=bool(hit)
                    C['matchedObliquePostAxis'+str(off)]+=bool(hit)and oblique
                    control[str(off)]=[oblique,hit]
                if form==310 and math.hypot(*t)>1e-10:
                    checked=False
                    origins=set()
                    for off in (56,80,104,128):
                        v=VEC.unpack_from(b,end+off)
                        if not finite(v)or math.hypot(*v)<1e-10:continue
                        checked=True
                        for mode,x in [('direct',v),('rows',tuple(dot(u,v)for u in axes(A))),
                                       ('columns',tuple(dot(u,v)for u in axes(transpose(A))))]:
                            if math.dist(t,x)<=1e-9:origins.add((off,mode,1))
                            if math.dist(t,tuple(-y for y in x))<=1e-9:origins.add((off,mode,-1))
                    C['comparableNonzeroPoints']+=checked
                    C['tripleMatchesNonzeroPoint']+=bool(origins)
                    attachment=sorted(origins)
                rows.append([h,i,code,a,z,n,p,err,sign,substantial,
                    math.hypot(*t)if finite(t)else None,matches,attachment,control])
    assert not W
    print(json.dumps(dict(counts=C,forms=[[*k,v]for k,v in sorted(flags.items())],rows=sorted(rows)),
        indent=1,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
