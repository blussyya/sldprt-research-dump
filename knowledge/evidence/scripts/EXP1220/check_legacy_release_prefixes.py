"""Check the release word before the older parameter block."""
from collections import Counter, defaultdict
from math import isfinite
from pathlib import Path
import json
import lzma
import struct
import sys

S=Path(__file__).resolve().parent.parent
sys.path.insert(0, str(S/"EXP1196"))
from read_legacy_parameter_blocks import EMPTY, MARK, NEG, ONE, PAIR, SHIFTS, inputs

STRING_DISTANCE={7000:191, 8000:191, 9000:191, 10000:191, 11000:215, 12000:223, 13000:227}


def history_versions(data):
    # Read History framing from the bytes, not the optional map annotations.
    at = 0
    def take(n):
        nonlocal at
        if at+n>len(data):
            raise ValueError("truncated History")
        q=data[at:at+n]
        at+=n
        return q

    def integer(n):
        return int.from_bytes(take(n),"little")

    def klass():
        t=integer(2)
        if t==65535:
            take(2)
            take(integer(2))
        elif not t&32768:
            raise ValueError("missing History class")

    klass()
    n=integer(4)
    if n>1000:
        raise ValueError("too many History records")
    codes=set()
    for _ in range(n):
        take(10)
        n=integer(1)
        if n==255:
            if integer(2)!=65534:
                raise ValueError("bad counted History string")
            n=integer(1)*2
        take(n)
        codes.add(integer(4))
        klass()
        dates=integer(4)
        if dates>100:
            raise ValueError("too many build dates")
        take(4*dates)
    return codes

def load(path):
    payload=path.read_bytes()
    return json.loads(lzma.decompress(payload) if path.suffix==".xz" else payload)


def read_marker_block(b, a, z, c):
    p=z-STRING_DISTANCE[c]
    if p<a or b[p:p+4]!=EMPTY or b[p+62:p+70]!=ONE or b[p+120:p+128]!=ONE:
        return None
    ends=[(u,v,w) for u in (118,122,126) for v in (82,86,90) for w in (38,42,46)
          if p-u>=a and u-v in (32,36) and v-w in (44,48)
          and b[p-u:p-u+8]==ONE and b[p-v:p-v+8]==NEG and b[p-w:p-w+12]==MARK]
    if len(ends)!=1:
        return None
    tail=p+184<=z and b[p+176:p+184]==PAIR
    return (p,*ends[0],tail)


def main(root, maps, pending, prior, dest):
    wanted=defaultdict(list)
    for h,i,c,a,z in load(pending) if str(pending)!="-" else ():
        wanted[h,i].append((c,a,z,None))
    for h,i,c,z,p,u,v,w,tail in load(prior)["rows"]:
        wanted[h,i].append((c,None,z,(p,u,v,w,tail)))
    counts=Counter()
    forms=defaultdict(Counter)
    rows=[]
    vertex=[]
    for f in inputs(root,maps):
        h,c=f["sha"][:8],f["version"]
        if not any(key[0]==h for key in wanted):
            continue
        ss={s["type"]:s for s in f["streams"]}
        releases={x for x in history_versions(ss["History"]["data"]) if 0<x<=c}
        for s in f["streams"]:
            i,b=s["id"],s["data"]
            for code,a,z,witness in wanted.pop((h,i),()):
                assert code==c
                counts["checkedBounds" if witness is None else "priorBounds"]+=1
                candidate=read_marker_block(b,0 if a is None else a,z,c)
                if candidate is None:
                    counts["unreadableBlock"]+=1
                    continue
                assert witness is None or tuple(witness)==candidate
                p,u,v,w,tail=candidate
                assert tail==(c>=11000)
                x=p-u-95
                if x<0 or (a is not None and x<a):
                    counts["releaseOutsideBounds"]+=1
                    continue
                release,zero,flag=struct.unpack_from("<III",b,x)
                if release not in releases or zero or flag not in (0,128,524416) or any(b[x+12:x+48]):
                    counts["unverifiedPrefix"]+=1
                    continue
                kept=dict(file=h,stream=i,code=c,new=witness is None,a=x,z=z,p=p,u=u,v=v,w=w,
                          tail=tail,release=release,flag=flag)
                rows.append(kept)
                controls=sum(struct.unpack_from("<I",b,x+j)[0] in releases for j in SHIFTS)
                counts["releaseShiftHits"]+=controls
                markers=[(p,EMPTY),(p-u,ONE),(p-v,NEG),(p-w,MARK),(p+62,ONE),(p+120,ONE)]
                if tail:
                    markers.append((p+176,PAIR))
                counts["markerShiftHits"]+=sum(b[y+j:y+j+len(m)]==m for y,m in markers for j in SHIFTS)
                counts["checked"]+=1
                counts["releaseEarlier"]+=release<c
                counts["flag128"]+=flag==128
                counts["flagZero"]+=flag==0
                forms[c][release]+=1
                if witness is None:
                    q=struct.unpack_from("<3d",b,p+4)
                    components=sum(abs(v)>1e-12 for v in q)
                    if all(map(isfinite,q)) and components>=2:
                        vertex.append([h,i,c,z+22,p-198,components])
    assert not wanted
    dest.write_text(json.dumps(dict(counts=counts,releases=forms,
                                    rows=sorted(rows,key=lambda r:(r["file"],r["stream"],r["a"])),
                                    vertexRows=sorted(vertex)),sort_keys=True,separators=(",",":"))+"\n")


if __name__=="__main__":
    main(*map(Path,sys.argv[1:]))
