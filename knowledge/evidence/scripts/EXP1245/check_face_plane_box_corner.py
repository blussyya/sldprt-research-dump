"""Check a world corner against the following placed sketch box."""
from bisect import bisect_left
from collections import Counter,defaultdict
import json
import lzma
import math
from pathlib import Path
import struct
import sys

BASE=Path(__file__).resolve().parent
DUMP = BASE.parent
sys.path[:0]=[str(DUMP/f'EXP{n}') for n in (183,226,228,266)]
from arrays import inputs
from face_poses import dot,pose
from repeat_faces import placements
from short_reference_prefixes import KEY,body_width,short,u16

TESTED=(4700,7000,8000,9000,10000,11000,12000,13000,14000,15000,16000,17000,18000,19000)
SHIFT=(-8,-4,-2,2,4,8)
EPS=1e-9

def load(p):
    return json.loads(lzma.decompress(p.read_bytes()) if p.suffix=='.xz' else p.read_text())

def record(b,z):
    o,n,p,R,at,t,end=pose(b,z+2)
    axes=tuple(R[k::3] for k in range(3))
    assert math.dist(n,axes[2])<=1e-12
    assert math.dist(t,tuple(-dot(o,e) for e in axes))<=1e-12
    box=struct.unpack_from('<4d',b,end-32)
    assert box[0]>box[1] and box[2]>box[3]
    return (o,n,axes,t,box,end)

def pointer_depth(c):
    return 32 if c==4700 else 34 if c<=12000 else 38

def tail(b,p,z):
    return p>=24 and not any(b[p-24:p]) and b[p+24:p+28]==struct.pack('<I',4) and not any(b[p+28:z])

def geometry(R,Q):
    o,n,axes,t,U,_=R
    local=tuple(dot(Q,e)+v for e,v in zip(axes,t))
    wanted=(U[1],U[2],0.)
    predicted=tuple(o[k]+axes[0][k]*U[1]+axes[1][k]*U[2] for k in range(3))
    return math.dist(local,wanted),math.dist(Q,predicted),struct.pack('<3d',*Q)==struct.pack('<3d',*predicted),local

def sibling_naming(b,entry,c):
    q=entry[-4]+body_width(c)
    # entry[-4] ends just after the nested component tag.
    for gap in (2,3):
        a=q+gap
        if a+58>len(b) or not short(u16(b,a-2)):
            continue
        if b[a:a+8] not in (bytes.fromhex('0100000000000000'),bytes([255])*8) or b[a+20:a+36]!=KEY or u16(b,a+36):
            continue
        p=a+38
        if not short(u16(b,p)) or u16(b,p+2) or not short(u16(b,p+4)):
            continue
        owner,stamp=struct.unpack_from('<II',b,p+8)
        if owner and 700_000_000<=stamp<=2_000_000_000:
            return p+8
    return None

def main(root,maps,source,out,mode):
    original=mode=='original'
    selected=defaultdict(list)
    originals={h[:8] for h in load(DUMP/'EXP186'/'atlas.json.xz')} if not original else set()
    if original:
        for h,c,i,k,a,z,l,r,_ in load(source)['rows']:
            if k=='Config-N-ResolvedFeatures' and l in ('copiedNamingLink.savedSecond','checkedCopiedName.nativeWord7') and r=='facePlanePose.classReference':
                selected[h[:8],i].append((a,z,l))
    targets={h for h,_ in selected}
    totals=Counter(); codes=defaultdict(Counter); rows=[]; missed=[]
    for f in inputs(root,maps):
        h,c=f['sha'][:8],f['version']
        if c not in TESTED or h in originals or (original and h not in targets):
            continue
        for s in f['streams']:
            i,b=s['id'],s['data']
            if s['type']!='Config-N-ResolvedFeatures':
                continue
            wanted=selected.pop((h,i),[]) if original else []
            if original and not wanted:
                continue
            anchors,entries=placements(b,c)
            declared_tags={r[-1][3] for r in entries if r[1] in anchors}
            repeated={r[0]:r for r in entries if r[1] not in anchors and r[-1][3] in declared_tags}
            other={}
            for z in repeated:
                try: other[z]=record(b,z)
                except (AssertionError,ValueError,struct.error,IndexError): continue
            oo=sorted(other)
            if not original:
                wanted=[(0,z,'independentRepeatedClass') for z in repeated]
            for a,z,kind in wanted:
                totals['candidates']+=1
                rid=repeated.get(z)
                if rid is None or z not in other:
                    totals['noTypedPose']+=1
                    missed.append([h,i,c,a,z,'typedPose'])
                    continue
                p=z-pointer_depth(c)
                if not tail(b,p,z) or p-24<a:
                    totals['unverifiedPointTail']+=1
                    missed.append([h,i,c,a,z,'pointTail'])
                    continue
                Q=struct.unpack_from('<3d',b,p)
                o,n,axes,t,U,_=R=other[z]
                localErr,predErr,bits,V=geometry(R,Q)
                controls={}
                for shift in SHIFT:
                    A=struct.unpack_from('<3d',b,p+shift)
                    sane=all(math.isfinite(q) and abs(q)<100 and (q==0 or abs(q)>1e-15) for q in A)
                    controls[str(shift)]=bool(sane and any(A) and geometry(R,A)[0]<=EPS)
                corners=[math.dist(V,(U[u],U[v],0.))<=EPS for u,v in ((0,2),(0,3),(1,3))]
                k=bisect_left(oo,z)
                peers=[other[oo[j]] for j in (k-1,k+1) if 0<=j<len(oo)]
                differing=[X for X in peers if X[:-1]!=R[:-1]]
                peer_matches=[geometry(X,Q)[0]<=EPS for X in differing]
                for C in (totals,codes[c]):
                    C['checkedPointTail']+=1
                    C['cornerWithin1nm']+=localErr<=EPS and predErr<=EPS
                    C['exactInverseBits']+=bits
                    C['alternateCornerMatches']+=sum(corners)
                    C['noncardinal']+=any(1e-12<abs(q)<1-1e-12 for e in axes for q in e)
                    C['otherPoseCompared']+=len(peer_matches)
                    C['otherPoseMatched']+=sum(peer_matches)
                    C['siblingNativeNameLocated']+=sibling_naming(b,rid,c) is not None
                    for shift,hit in controls.items():
                        C['offsetShift'+shift]+=hit
                rows.append(dict(file=h,stream=i,code=c,gapStart=a,leftKind=kind,point=p,tag=z,poseEnd=R[-1],
                                 nextSourceAt=sibling_naming(b,rid,c),localError=localErr,inverseError=predErr,
                                 exactBits=bits,alternateControls=corners,shiftControls=controls))
    assert not selected,len(selected)
    rows.sort(key=lambda r:(r['file'],r['stream'],r['tag']))
    out.write_text(json.dumps(dict(counts=totals,byCode=codes,rows=rows,missed=sorted(missed)),
                              sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(totals,sort_keys=True))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:5]),sys.argv[5])
