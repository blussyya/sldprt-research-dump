"""Reconstruct an indexed legacy plane from the two archived reference axes."""
from collections import Counter,defaultdict
from bisect import bisect_right
import json
import lzma
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,203,225,620,1249,1251)]
from arrays import inputs
from feature_nodes import body,candidates,features_tag,xml
from placements import planes,transpose
from reference_axis_spans import lightweight_axes
from check_reference_plane_pose_copies import BAD,read_pose
from check_reference_plane_bounds import rectangles,dot as affine

X=struct.Struct('<3d')
U=struct.Struct('<I')
TOL=1e-9
ROT=1e-12
SHIFTS=(-4,-2,2,4)

def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])

def dot(a,b):
    return sum(x*y for x,y in zip(a,b))

def test(b,a,z,owner,after,plane,interval,axes,nodes):
    p=a+148
    if a<0 or z-a!=839 or not b.startswith(bytes(20),a):
        return None
    v=read_pose(b,p,z)
    if v is None:
        return None
    O,N,R,T,lit,err,flag,end=v
    if lit or flag!=1 or end!=a+301 or b[end]:
        return None
    A0,A1=(U.unpack_from(b,a+j)[0] for j in (412,626))
    if A0==A1 or any(j not in axes or j not in nodes or nodes[j][0]>=a for j in (A0,A1)):
        return None
    P,Q,D,E=(X.unpack_from(b,a+j) for j in (486,700,510,724))
    if not all(map(math.isfinite,(*P,*Q,*D,*E))) or math.dist(D,E)>ROT:
        return None
    plane_bit=(struct.pack('<6d',*O,*N)==struct.pack('<6d',*plane[0],*plane[1]),
               struct.pack('<12d',*R,*T)==struct.pack('<12d',*plane[2],*plane[3]))
    axis_a,axis_b=axes[A0],axes[A1]
    bitstarts=(X.pack(*P)==X.pack(*axis_a[1]),X.pack(*Q)==X.pack(*axis_b[1]))
    bitdirections=(X.pack(*D)==X.pack(*axis_a[4]),X.pack(*E)==X.pack(*axis_b[4]))
    coords=max(math.dist(P,axis_a[1]),math.dist(Q,axis_b[1]))
    directions=max(math.dist(D,axis_a[4]),math.dist(E,axis_b[4]))
    q=tuple(y-x for x,y in zip(P,Q))
    F=cross(D,q)
    length=math.hypot(*F)
    if length<=TOL:
        return None
    n=tuple(x/length for x in F)
    dist=dot(n,P)
    o=tuple(x*dist for x in n)
    x_axis=cross(D,n)
    rebuilt_R=tuple(v for vector in zip(x_axis,D,n) for v in vector)
    rebuilt_T=tuple(-dot(rebuilt_R[k::3],o) for k in range(3))
    U0=(abs(dot(N,P)-dot(N,O)),abs(dot(N,Q)-dot(N,O)))
    B=struct.unpack_from('<4d',b,end+1)
    corner=affine(transpose(R),X.unpack_from(b,a+112),T)
    limit_bits=b[end+1:end+33]==interval
    negative_normal=math.dist(tuple(-x for x in n),N)
    shift=[]
    for d in SHIFTS:
        shift.append([b[p+d:p+d+48]==b[p:p+48],
                      U.unpack_from(b,a+412+d)[0]==A0,
                      U.unpack_from(b,a+626+d)[0]==A1,
                      math.dist(X.unpack_from(b,a+486+d),axis_a[1])<=TOL,
                      math.dist(X.unpack_from(b,a+700+d),axis_b[1])<=TOL])
    return dict(plane=owner,nextSketch=after,axisIds=[A0,A1],at=a,end=z,
                pose=p,planeBits=plane_bit,limitBits=limit_bits,axisStartBits=bitstarts,
                axisDirectionBits=bitdirections,axisStartResidualMetres=coords,
                axisDirectionResidual=directions,planeNormalResidual=math.dist(n,N),
                reversedNormalResidual=negative_normal,planeOriginResidualMetres=math.dist(o,O),
                rotationResidual=math.dist(rebuilt_R,R),translationResidualMetres=math.dist(rebuilt_T,T),
                axisPlaneResidualMetres=max(U0),cornerResidualMetres=math.dist(corner,(B[1],B[2],0.)),
                shifted=shift)

def main(fixtures,maps,source,out):
    net=str(source)=='-'
    previous=set(json.loads(lzma.decompress((BASE/'EXP186'/'atlas.json.xz').read_bytes())))
    targets=defaultdict(list)
    if not net:
        for h,i,a,z in json.load(source.open()):
            targets[h,i].append((a,z))
    stats=Counter()
    result=[]
    seen=set()
    for f in inputs(fixtures,maps):
        h,c=f['sha'],f['version']
        if c!=9000 or h in seen or (net and h in previous):
            continue
        seen.add(h)
        stats['files']+=1
        streams={s['name']:s for s in f['streams']}
        kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        keys={(int(q.get('id')),q.get('Name')):q.tag for q in xml(kw) if q.get('id') and q.get('Name')}
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            b,i=s['data'],s['id']
            q=targets.pop((h,i),[])
            if not net and not q:
                continue
            try:
                lw=streams[s['name'].replace('-ResolvedFeatures','-LWDATA')]
                L=planes(lw,c); B=rectangles(lw,c)
                axes={v[0]:v[1:] for v in lightweight_axes(lw['data'])}
                N=[(a,z,j,n,keys[j,n])for a,z,j,n in candidates(b,features_tag(b)) if (j,n) in keys]
            except BAD:
                stats['unreadable']+=1
                continue
            nodes={j:(a,n,typ) for a,z,j,n,typ in N}
            ends=[r[0] for r in N]
            if net:
                for (_,start,owner,_,_), (stop,_,after,_,typ) in zip(N,N[1:]):
                    if owner not in L or typ!='Sketch':
                        continue
                    stats['planeToSketch']+=1
                    try:parsed,_=body(b,start,stop,c)
                    except BAD:continue
                    if parsed:
                        q.append((parsed[3]+4,stop))
            for a,z in q:
                k=bisect_right(ends,a)-1
                if k<0 or k+1>=len(N) or z!=N[k+1][0]:
                    continue
                _,start,owner,_,_=N[k]
                after=N[k+1][2]
                if owner not in L or N[k+1][4]!='Sketch':
                    continue
                try:parsed,_=body(b,start,z,c)
                except BAD:continue
                if not parsed or parsed[3]+4!=a:
                    continue
                stats['boundedTransitions']+=1
                stats['width839']+=z-a==839
                witness=test(b,a,z,owner,after,L[owner],B[owner],axes,nodes)
                if witness is None:
                    continue
                stats['matchedEnvelope']+=1
                stats['exactPoseBits']+=all(witness['planeBits'])
                stats['exactLimitsBits']+=witness['limitBits']
                stats['exactAxisStartBits']+=all(witness['axisStartBits'])
                stats['exactAxisDirectionBits']+=all(witness['axisDirectionBits'])
                stats['axisGeometry']+=witness['axisStartResidualMetres']<=TOL and witness['axisDirectionResidual']<=ROT
                stats['signedPlaneNormal']+=witness['planeNormalResidual']<=ROT
                stats['planeOrigin']+=witness['planeOriginResidualMetres']<=TOL
                stats['rotationFromAxes']+=witness['rotationResidual']<=ROT
                stats['translationFromAxes']+=witness['translationResidualMetres']<=TOL
                stats['boxCorner']+=witness['cornerResidualMetres']<=TOL
                stats['shifted']+=sum(map(sum,witness['shifted']))
                stats['sameAlternativePlane']+=sum(v==L[owner] for j,v in L.items() if j!=owner)
                result.append(dict(file=h,stream=i,code=c,**witness))
    assert not targets
    out.write_text(json.dumps(dict(counts=stats,rows=sorted(result,key=lambda r:(r['file'],r['stream'],r['at']))),
                              sort_keys=True,separators=(',',':'))+'\n')
    print(stats)

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
