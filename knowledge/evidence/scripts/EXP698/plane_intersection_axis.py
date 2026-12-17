"""Read both plane references and placement copies in a plane-intersection axis."""
from collections import Counter,defaultdict
import json
import lzma
import math
from pathlib import Path
import re
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(BASE/f'EXP{x}') for x in (183,191,203,620,626,226)]
from arrays import inputs,u16,u32
from axis_plane_sources import TAG,TYP,ERRORS,width
from feature_nodes import candidates,features_tag,xml
from face_poses import I
from manager import string
from reference_axis_spans import XYZ,dot


def placement_gap(code):
    if code < 9000:
        return 78
    if code < 13000:
        return 86
    if code < 15000:
        return 94
    if code == 16000:
        return 98


def copied_pose(b,p,stop):
    if p+106>stop:
        return
    v=struct.unpack_from('<6dB',b,p)
    o,n,f=v[:3],v[3:6],v[6]
    if f not in (0,1) or not all(math.isfinite(x) for x in o+n) or abs(math.hypot(*n)-1)>1e-12:
        return
    go=p+49
    at=go+72*f
    end=at+57
    if end>stop:
        return
    R=struct.unpack_from('<9d',b,go) if f else I
    t=struct.unpack_from('<4dB3d',b,at)
    if not all(math.isfinite(x) for x in R+t) or t[3]!=1 or t[4] not in (0,1):
        return
    if not all(abs(dot(R[i::3],R[j::3])-int(i==j))<=1e-12 for i in range(3) for j in range(3)):
        return
    if math.dist(n,R[2::3])>1e-12:
        return
    want=tuple(-dot(o,R[i::3]) for i in range(3))
    if math.dist(want,t[:3])>1e-9:
        return
    return (o,n,R),f,go,at,end


def same(q,ground):
    return bool(q and math.dist(q[0][0],ground[0])<=1e-9
                and math.dist(q[0][1],ground[1])<=1e-12
                and math.dist(q[0][2],ground[2])<=1e-12)


def cross(a,b):
    return tuple(a[i]*b[j]-a[j]*b[i] for i,j in ((1,2),(2,0),(0,1)))


def link(b,x,stop,code):
    if x+2>stop:
        return
    literal=b.startswith(TAG,x)
    if not literal and not 0x8000<=u16(b,x)<65535:
        return
    p=x+(len(TAG) if literal else 2)
    start=p+4
    before_id=start+width(code)
    end=before_id+8
    if end>stop or not all(0x8000<=u16(b,j)<65535 for j in (p,p+2)):
        return
    if b[start:start+2]!=bytes.fromhex('0200'):
        return
    if code>=11000 and b[start+43:start+59]!=b'\xff'*16:
        return
    ident,second=struct.unpack_from('<II',b,before_id)
    return p,start,before_id,end,ident,second,int(literal)


def ordered_axis(D,n0,n1):
    v=cross(n0,n1)
    l=math.hypot(*v)
    return l>1e-8 and math.dist(D,tuple(x/l for x in v))<=1e-11


def main(root,maps,first_ranges,out):
    W=defaultdict(list)
    c=Counter()
    versions=Counter()
    rows=[]
    for d,i,F in json.loads(lzma.decompress(first_ranges.read_bytes())):
        W[d,i].append((F[0][0],F[-1][1],F[-2][0],F[0][2]))
    for f in inputs(root,maps):
        d,code=f['sha'][:8],f['version']
        if not any(k[0]==d for k in W):
            continue
        kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
        names={(int(n.get('id')),n.get('Name')) for n in xml(kw) if n.get('id') and n.get('Name')}
        all_streams={s['name']:s for s in f['streams']}
        for s in f['streams']:
            b,i=s['data'],s['id']
            if not W[d,i]:
                continue
            lw=all_streams.get(s['name'].removesuffix('-ResolvedFeatures')+'-LWDATA')
            if not lw:
                continue
            local=lw['data'];plane={}
            for m in re.finditer(re.escape(TYP),local):
                try:
                    q,name=string(local,m.end())
                    k=u32(local,q)
                    u=struct.unpack_from('<25d',local,q+12)
                except ERRORS:
                    continue
                if (k,name) in names:
                    o,n,R=u[:3],u[3:6],u[16:25]
                    if abs(math.hypot(*n)-1)<=1e-12 and math.dist(n,R[2::3])<=1e-12:
                        plane[k]=(o,n,R)
            ns=sorted(p for p,_,k,n in candidates(b,features_tag(b)) if (k,n) in names)
            known_short={u16(b,a) for a,_,_,kind in W[d,i] if kind=='shortPlaneClass'}
            for a,z,p,_ in W[d,i]:
                first=u32(b,p)
                stop=min((v for v in ns if v>z),default=len(b))
                gap=placement_gap(code)
                c['firstReferences']+=1
                if gap is None or first not in plane:
                    c['noSupportedFirstReference']+=1
                    continue
                before=z+gap
                q0=copied_pose(b,before,stop)
                for v in (-2,2):
                    c['firstPoseShiftControl']+=same(copied_pose(b,before+v,stop),plane[first])
                if not same(q0,plane[first]):
                    c['firstPoseMiss']+=1
                    continue
                c['firstPose']+=1
                _,flag0,go0,tail0,mid=q0
                found=link(b,mid,stop,code)
                for v in (-2,2,8):
                    trial=link(b,mid+v,stop,code)
                    c[f'secondLinkShift{v:+}Control']+=bool(trial and trial[4] in plane and trial[4]!=first)
                if not found:
                    c['unreadSecondLink']+=1
                    continue
                klass,component,feature,end,second,word,literal=found
                if second==first or second not in plane:
                    c['secondNameMiss']+=1
                    continue
                o0,n0,_=plane[first]
                o1,n1,_=plane[second]
                ends=[XYZ.unpack_from(b,a-112),XYZ.unpack_from(b,a-88)]
                D=XYZ.unpack_from(b,a-48)
                if not all(abs(dot(tuple(x-y for x,y in zip(v,o)),n))<=1e-9
                           for v in ends for o,n in ((o0,n0),(o1,n1))):
                    c['planeLevelMiss']+=1
                    continue
                if not ordered_axis(D,n0,n1):
                    c['orderedCrossMiss']+=1
                    continue
                c['reversedPlaneControl']+=ordered_axis(D,n1,n0)
                c['duplicatePlaneControl']+=ordered_axis(D,n0,n0)
                c['signedTwoPlaneAxis']+=1
                c['twoPlaneAxisWithFirstRotation']+=flag0
                c['secondShortPreviouslySeen']+=not literal and u16(b,mid) in known_short
                c['secondShortNotInFirstReferences']+=not literal and u16(b,mid) not in known_short
                end_gap=end+gap
                q1=copied_pose(b,end_gap,stop)
                for v in (-2,2):
                    c['secondPoseShiftControl']+=same(copied_pose(b,end_gap+v,stop),plane[second])
                if not same(q1,plane[second]):
                    c['secondPoseMiss']+=1
                    continue
                _,flag1,go1,tail1,last=q1
                c['secondPose']+=1
                c['twoPlaneAxisWithSecondRotation']+=flag1
                versions[code,gap]+=1
                rows.append([d,i,code,a,stop,first,second,word,
                             [before,go0,tail0,mid,flag0],
                             [mid,klass,component,feature,end,literal],
                             [end_gap,go1,tail1,last,flag1]])
    out.write_text(json.dumps(dict(counts=c,byRelease=[[a,b,n] for (a,b),n in sorted(versions.items())],
                                   rows=sorted(rows)),sort_keys=True,indent=2)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
