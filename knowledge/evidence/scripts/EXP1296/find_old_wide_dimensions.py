"""Find older wide dimension frames from named scalars, without existing frame positions."""
from bisect import bisect_right
from collections import Counter, defaultdict
import json
import lzma
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
if not (BASE/'EXP183').is_dir():BASE=Path('research/knowledge/evidence/scripts').resolve()
sys.path[:0]=[str(BASE/f'EXP{n}')for n in (1209,1269,458,195,183)]
from arrays import inputs
from parameters import NUMBER, candidates, features_tag, keyword
from named_scalars import generic
from check_parameter_display_frames import decode, dot, cross, neg, strings, IDENTITY
from check_dimension_attachment_pairs import check

EPS=1e-12
NANOMETER=1e-9
MARK=b'\x01\x00\x01'
BAD=(AssertionError,IndexError,ValueError,struct.error,KeyError)
SHIFTS=(-4,-2,2,4)


def gate(b,S):
    F=S+154
    if F+129>len(b)or F<125 or b[F-3:F]!=MARK:
        return None
    frame=decode(b,F)
    if not frame or frame[-1]!=1:
        return None
    _,_,R,t,_=frame
    A=R+tuple(zip(*R))
    U=struct.unpack_from('<3d',b,F-51)
    V=struct.unpack_from('<3d',b,F-27)
    v=abs(struct.unpack_from('<d',b,S)[0])
    if not math.isfinite(v)or v>10 or not all(math.isfinite(x)for x in (*U,*V,*t)):
        return None
    if max(abs(math.hypot(*U)-1),abs(math.hypot(*V)-1),abs(dot(U,V)))>EPS:
        return None
    H=cross(U,V)
    if not any(min(math.dist(H,row),math.dist(H,neg(row)))<=EPS for row in A):
        return None
    t=strings(b,F+113)
    if not t:
        return None
    ends=[x for x in (282,310) if b[t[-1]+x+80:t[-1]+x+152]==IDENTITY]
    if len(ends)!=1:
        return None
    m=check(b,F-125,F,v)
    if m is None:
        return None
    res,pts=m
    if res['plane']>NANOMETER:
        return None
    W=tuple(y-x for x,y in zip(*pts))
    return F,ends[0],v,res,(
        v>NANOMETER and abs(abs(dot(U,W))-v)<=NANOMETER,
        v>NANOMETER and abs(abs(dot(V,W))-v)<=NANOMETER,
    )


def named_length(v,obs):
    for x in obs:
        m=NUMBER.fullmatch(x)
        if m is None:continue
        k,val,ang=m.groups()
        if k or ang:continue
        q=val.replace(',','.')
        target=abs(float(q))
        tol=.5*10**(-len(q.partition('.')[2]))+1e-10
        if any(abs(v-target*s)<=tol*s for s in (.001,.0254,.01,1.0)):
            return True
    return False


def main(root,maps,prior,out):
    frames=json.loads(lzma.decompress(prior.read_bytes()))['rows']
    expected={(r['file'],r['stream'],r['start'])for r in frames if r['width']-r['fromStrings']==150}
    C=defaultdict(Counter)
    rows=[]
    for f in inputs(root,maps):
        h,c=f['sha'],f['version']
        if c not in (7000,8000,9000):
            continue
        g=C[c]
        g['parts']+=1
        kk=next((s for s in f['streams']if s['type']in ('KeyWords','KeyWords__ZLB')),None)
        if not kk:continue
        try:K,L=keyword(kk)
        except BAD:continue
        for s in f['streams']:
            if s['type']!='Config-N-ResolvedFeatures':continue
            b,i=s['data'],s['id']
            tag=features_tag(b)
            N=[(a,n)for a,z,k,n in candidates(b,tag)if (k,n)in K]
            X=[a for a,n in N]
            for at,end,value,name,kind in generic(b,tag,c):
                j=bisect_right(X,at)-1
                if j<0:continue
                g['namedParameters']+=1
                opts=[]
                for d in (0,4):
                    if (v:=gate(b,value+d)) is not None:
                        opts.append((d,v))
                if not opts:continue
                if len(opts)!=1:
                    g['ambiguousScalar']+=1
                    continue
                d,(F,k,v,res,P)=opts[0]
                named=named_length(v,L.get(name+'@'+N[j][1],()))
                prev=(h,i,F) in expected
                g['shape']+=1
                g['valueOffset'+str(d)]+=1
                g['existingFrame']+=prev
                g['newFrame']+=not prev
                g['namedLength']+=named
                g['namedNewLength']+=named and not prev
                g['pointOrigin']+=res['origin']<=NANOMETER
                g['distance']+=v>NANOMETER and res['lengthResidual']<=NANOMETER
                g['projectFirst']+=P[0]
                g['projectSecond']+=P[1]
                g['positiveNewLength']+=not prev and v>NANOMETER and (P[0]or P[1])
                g['shiftedFrame']+=sum(gate(b,value+d+shift)is not None for shift in SHIFTS if value+d+shift>=0)
                rows.append([h,i,c,value,value+d,F,k,named,prev,res['origin']<=NANOMETER,
                             v>NANOMETER and res['lengthResidual']<=NANOMETER,P])
    data=dict(counts=sum(C.values(),Counter()),byCode=C,rows=sorted(rows))
    out.write_text(json.dumps(data,sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(dict(counts=data['counts'],byCode=C),sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
