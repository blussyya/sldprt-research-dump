"""EXP-650. Compare adjacent translated point pairs to the measured cap points."""
import json
import lzma
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183,203,630)]
from feature_nodes import inputs
from feature_body_lists import declaration

TOL=1e-9
FAVORITE=declaration('moFavoriteHandle_c')+struct.pack('<Ii',0,-1)


def target(paths):
    out={}
    for path in paths:
        for r in json.loads(path.read_text())['rows']:
            d,i,c,base=r[:4]
            if len(r)==11:
                n,point_offsets=r[4:6]
                off=point_offsets[0]
                limit=n
            else:
                options=r[8]
                if len(options)!=1:
                    continue
                off=options[0][0]
                limit=None
            if off not in (21,23):
                continue
            k=d,i,base
            old=out.setdefault(k,(c,off,limit))
            assert old==(c,off,limit)
    return out


def diff(a,b):
    return tuple(x-y for x,y in zip(a,b))


def dot(a,b):
    return sum(x*y for x,y in zip(a,b))


def point(b,p):
    return struct.unpack_from('<3d',b,p)


def measure(b,base,offset,shift):
    u=base+offset
    p=u+262+shift
    A,B=point(b,u),point(b,u+24)
    C,D,E,F=(point(b,p+t) for t in (0,24,48,72))
    if not all(map(math.isfinite,(*A,*B,*C,*D,*E,*F))):
        return
    delta=diff(B,A)
    d=math.hypot(*delta)
    if not TOL<d:
        return
    translation=diff(C,A)
    if (math.hypot(*translation)<=TOL or math.dist(diff(D,C),delta)>TOL
            or abs(dot(delta,translation))/d>TOL
            or math.dist(translation,diff(D,B))>TOL
            or math.dist(D,E)>TOL or math.dist(C,F)>TOL):
        return
    first=b[p:p+24]==b[p+72:p+96]
    second=b[p+24:p+48]==b[p+48:p+72]
    return p,first,second


def main(root,maps,dest,*studies):
    expected=target(studies)
    counts=Counter()
    by=defaultdict(Counter)
    proven=[]
    for f in inputs(root,maps):
        d,code=f['sha'][:8],f['version']
        if not any(k[0]==d for k in expected):
            continue
        for s in f['streams']:
            b,i=s['data'],s['id']
            spec=[(k,v) for k,v in expected.items() if k[:2]==(d,i)]
            for key,(c,off,limit) in spec:
                assert c==code
                _,_,a=key
                del expected[key]
                c0=by[c]
                c0['shortLayoutCases']+=1
                if a+off+262+98>len(b):
                    continue
                got=measure(b,a,off,0)
                if got is None:
                    continue
                p,one,two=got
                # A literal favorite provides a second boundary for the held-out records.
                marker=b.find(FAVORITE,p+96,min(a+1000,len(b)))
                arch=limit is not None and p+96<=a+limit
                literal=marker>=p+96 and marker-a in (513,515)
                c0['translatedForwardAndReversePairs']+=1
                c0['firstPointBitwiseEqual']=c0['firstPointBitwiseEqual']+one
                c0['secondPointBitwiseEqual']=c0['secondPointBitwiseEqual']+two
                c0['bothBitwiseEqual']+=one and two
                c0['archivePlacementBounds']=c0['archivePlacementBounds']+arch
                c0['literalFavoriteBounds']=c0['literalFavoriteBounds']+literal
                c0['shiftedMinusTwo']+=measure(b,a,off,-2) is not None
                c0['shiftedPlusTwo']+=measure(b,a,off,2) is not None
                proven.append([d,i,c,p,p+96,arch,literal,one,two])
    assert not expected
    for group in by.values():
        counts.update(group)
    raw=json.dumps(sorted(proven),separators=(',',':')).encode()
    dest.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(counts=counts,byCode=by),sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
