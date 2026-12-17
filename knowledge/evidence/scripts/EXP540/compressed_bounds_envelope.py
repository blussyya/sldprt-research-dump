"""EXP-540. Read the framing bytes around compressed display bounds."""
from collections import Counter, defaultdict
from pathlib import Path
import gzip
import hashlib
import json
import lzma
import math
import struct
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (183,190,340)]
from arrays import inputs,u32
from prefixes import arr
from expanded_face_arrays import expansion


def evidence(n):
    return json.loads(gzip.decompress((BASE/f'EXP{n}'/'ranges.json.gz').read_bytes()))


def geometry(b,a,z):
    v,_=arr(b,a,z,4,8)
    w,n=arr(b,v,z,12,100)
    e,m=arr(b,w,z,12,100)
    assert n==m
    return (struct.iter_unpack('<3f',b[v+16:w]),struct.iter_unpack('<3f',b[w+16:e]))


def main(root,maps,reader,dest):
    bound=defaultdict(list)
    extra={(d,i,j,z):s[0] for d,i,j,c,z,n,s in evidence(381)}
    foot={(d,i,j,at):form for d,i,j,c,at,pos,form,*_ in evidence(390)}
    for d,i,j,c,a,z,lim,r in evidence(340):
        bound[d,i,j].append((a,z,lim,r))
    counts=defaultdict(Counter)
    prefix=Counter()
    out=[]
    for f in inputs(root,maps):
        d,c=f['sha'],f['version']
        g=counts[c]
        for s in f['streams']:
            i=s['id']
            for j,pt in enumerate(s['parts']):
                if not (rows:=bound.pop((d,i,j),[])):
                    continue
                b=expansion(s,pt,reader)
                for a,z,lim,r in rows:
                    p,q,_=next(x for x in r if x[2]=='bounds')
                    h=p-12
                    triple=struct.unpack_from('<3I',b,h)
                    g['faces']+=1
                    prefix[c,*triple]+=1
                    g['prefixTwoEarlyMatches']+=struct.unpack_from('<3I',b,h-2)==triple
                    g['prefixTwoLateMatches']+=struct.unpack_from('<3I',b,h+2)==triple
                    t=extra.pop((d,i,j,z),None)
                    end=t if t is not None else lim
                    dia=None
                    if t is None or t==q+48:
                        assert q+8<=end
                        w=struct.unpack_from('<d',b,q)[0]
                        radius=struct.unpack_from('<d',b,q-8)[0]
                        g['f64AfterRadius']+=1
                        g['twiceRadiusRawBits']+=b[q:q+8]==struct.pack('<d',2*radius)
                        g['twiceRadiusWithin1nm']+=abs(w-2*radius)<=1e-9
                        g['minusOne']+=w==-1
                        g['rightShiftTwiceRadiusWithin1nm']+=abs(struct.unpack_from('<d',b,q+2)[0]-2*radius)<=1e-9
                        dia='sphereDiameter' if abs(w-2*radius)<=1e-9 else 'scalarMinusOne' if w==-1 else 'scalarUnknown'
                    a0=q+8 if dia else q
                    if t is not None:
                        assert t-a0==40
                        v=struct.unpack_from('<10I',b,a0)
                        g['wordFrames']+=1
                        g['frameWords1And9BothOne']+=v[1]==v[9]==1
                        g['frameWords0_3_4Boolean']+=all(v[k] in (0,1) for k in (0,3,4))
                        g['opaqueWordAt8Nonzero']+=v[2]!=0
                        g['opaqueFourWordsAllZero']+=not any(v[5:9])
                        g['shiftedOneMarkers']+=u32(b,a0+6)==u32(b,a0+38)==1
                        u=struct.unpack_from('<4f',b,a0+20)
                        n,off=u[:3],u[3]
                        g['fourFloatsFinite']+=all(math.isfinite(w) for w in u)
                        if all(math.isfinite(w) for w in u) and abs(math.hypot(*n)-1)<=1e-5:
                            X,N=geometry(b,a,z)
                            xyz=[sum(x*y for x,y in zip(n,xyz)) for xyz in X]
                            normals=[abs(sum(x*y for x,y in zip(n,norm))) for norm in N]
                            g['firstThreeFloatUnit']+=1
                            g['unitFirstThreeParallelToSavedNormals']+=min(normals)>=1-1e-5
                            g['unitPlanePlusWithin1um']+=max(abs(w+off) for w in xyz)<=1e-6
                            g['unitPlaneMinusWithin1um']+=max(abs(w-off) for w in xyz)<=1e-6
                        form=foot.get((d,i,j,r[-1][1]))
                        if c==7000 and form:
                            g['compareLongFooter']+=1
                            g['flagAt12AgreesWithLongFooter']+=(v[3]==1)==(form in ('longTail','appearanceThenTail'))
                    out.append([d[:8],i,j,c,h,p,q,dia,a0,t])
    assert not bound and not extra
    out.sort()
    raw=json.dumps(out,separators=(',',':')).encode()
    dest.write_bytes(lzma.compress(raw,preset=9))
    print(json.dumps(dict(counts={c:v for c,v in counts.items() if v},
                          prefixWords=[[*k,n] for k,n in sorted(prefix.items())],
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
