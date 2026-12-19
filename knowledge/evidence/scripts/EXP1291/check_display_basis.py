"""Use two saved directions to check the display normal and the dimension projection."""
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
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (1209,183)]
from arrays import inputs
from check_parameter_display_frames import cross, decode, dot, neg

EPS=1e-12
NANOMETRE=1e-9
MARKER=b'\x01\0\x01'
SHIFTS=(-4,-2,2,4)
VARIANTS={148,149,150,239,257,261,277}


def load(p):
    return json.loads(lzma.decompress(p.read_bytes())if p.suffix=='.xz'else p.read_bytes())


def pair(b,a,F):
    if a<0 or a+48>len(b):
        return None
    v=struct.unpack_from('<6d',b,a)
    Y,Z=v[:3],v[3:]
    if not all(math.isfinite(x)for x in v):
        return None
    if max(abs(math.hypot(*Y)-1),abs(math.hypot(*Z)-1),abs(dot(Y,Z)))>EPS:
        return None
    N=cross(Y,Z)
    aligned=[j for j,x in enumerate(F)if min(math.dist(N,x),math.dist(N,neg(x)))<=EPS]
    return (Y,Z,aligned) if aligned else None


def sign(v,x):
    if math.dist(v,x)<=EPS:
        return 1
    if math.dist(v,neg(x))<=EPS:
        return -1
    return 0


def directions(Y,Z,F):
    choices=[]
    for j in (0,3):
        for a in range(j,j+3):
            for b in range(j,j+3):
                if a!=b and (r:=sign(Y,F[a])) and (s:=sign(Z,F[b])):
                    choices.append([a,b,r,s])
    return choices


def values(b,a,U,Y,Z):
    if a<0 or a+48>len(b):
        return None
    x=struct.unpack_from('<6d',b,a)
    if not all(math.isfinite(v)and abs(v)<=100 for v in x):
        return None
    W=tuple(v-u for u,v in zip(x[:3],x[3:]))
    f=dot(W,Y)
    normal=abs(dot(W,cross(Y,Z)))
    direct=abs(math.hypot(*W)-abs(U))<=NANOMETRE
    return [direct,abs(abs(f)-abs(U))<=NANOMETRE,
            abs(abs(dot(W,Z))-abs(U))<=NANOMETRE,abs(f-U)<=NANOMETRE,
            normal<=NANOMETRE,math.hypot(*W)<=NANOMETRE]


def main(root,maps,anchors,out):
    expected=defaultdict(list)
    for r in load(anchors)['rows']:
        expected[r['file'],r['stream']].append(r)
    C=defaultdict(Counter)
    rows=[]
    for f in inputs(root,maps):
        h=f['sha']
        for s in f['streams']:
            i=s['id']
            b=s['data']
            for r in expected.pop((h,i),()):
                z=r['start']
                n=r['width']-r['fromStrings']
                a=z-n
                if n<51:
                    continue
                frame=decode(b,z)
                assert frame is not None and frame[-1]==1 and a>=8
                _,det,R,_,_=frame
                F=R+tuple(zip(*R))
                g=C[n]
                g['checked']+=1
                orth=pair(b,z-51,F)
                g['conditionedWidths']+=n in VARIANTS
                if orth is None:
                    g['noPair']+=1
                    rows.append([h,i,f['version'],a,z,n,None,None,None])
                    continue
                Y,Z,normal=orth
                same=directions(Y,Z,F)
                marker=b[z-3:z]==MARKER
                shifts=sum(pair(b,z-51+k,F)is not None for k in SHIFTS)
                g['pairWithFrameNormal']+=1
                g['marker']+=marker
                g['pairShift']+=shifts
                g['pairsFromOtherFrameAxis']+=2 not in normal and 5 not in normal
                g['axisMatch']+=bool(same)
                g['noncardinal']+=r['noncardinal']
                g['noncardinalAxisMatch']+=r['noncardinal']and bool(same)
                g['pairOutsideWidthSet']+=n not in VARIANTS
                calc=None
                if n in (148,149) and marker:
                    U=struct.unpack_from('<d',b,a-8)[0]
                    v=values(b,z-125,U,Y,Z)
                    if v is not None and math.isfinite(U):
                        if abs(U)<=NANOMETRE:
                            g['zeroScalar']+=1
                            g['zeroCoincident']+=v[-1]
                        else:
                            direct,along,across,signed,planar,coincident=v
                            g['positiveAbsoluteScalar']+=1
                            g['direct']+=direct
                            g['alongFirst']+=along
                            g['alongSecond']+=across
                            g['signedFirst']+=signed
                            g['withinPlane']+=planar
                            g['onlyFirstProjection']+=not direct and along and not across
                            control=sum(q is not None and (q[0] or q[1])
                                        for k in SHIFTS if (q:=values(b,z-125+k,U,Y,Z))is not None)
                            g['positiveScalarShift']+=control
                            calc=[z-125,v,control]
                rows.append([h,i,f['version'],a,z,n,[normal,same,marker,shifts],r['noncardinal'],calc])
    assert not expected
    totals=sum(C.values(),Counter())
    data=dict(total=totals,byWidth=C,rows=sorted(rows))
    out.write_text(json.dumps(data,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(data['byWidth'],sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
