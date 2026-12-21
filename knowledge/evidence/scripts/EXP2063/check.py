"""Test the short-word lead against typed same-stream pose and naming records."""
from collections import Counter, defaultdict
from hashlib import sha256
from pathlib import Path
import base64, json, lzma, re, struct, sys

S,D,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
sys.path[:0]=[str(S/'EXP228')]
from repeat_faces import placements

def load(p):
    return json.loads(lzma.decompress(p.read_bytes()))

orig=mode=='original'
W=defaultdict(dict)
if orig:
    for h,i,c,a,z,*_ in json.loads((D/'scope.json').read_bytes())['rows']:
        W[h[:8],i][z]=a
P=defaultdict(list)
for r in load(S/'EXP1245'/('corner-prelude-run.json.xz' if orig else 'corner-prelude-net.json.xz'))['rows']:
    if r['earlierString'] is not None:
        P[r['file'],r['stream']].append(r)
N={}
for r in load(S/'EXP1245'/('box-corner-native-run.json.xz' if orig else 'box-corner-native-net.json.xz'))['rows']:
    N[r['file'],r['stream'],r['tag']]=r
source=defaultdict(list)
for h,i,at,typ,width,_,owners in load(S/'EXP1160'/('original-copied-native-words.json.xz' if orig else 'net-copied-native-words.json.xz')):
    if owners:
        source[h,i].append(at-16)
C=Counter(); out=[]; checked=set(); used=set()
for ln in sys.stdin:
    h,c,ss=json.loads(ln)
    for i,name,d in ss:
        k=(h[:8],i)
        if (orig and k not in W) or (not orig and k not in P):continue
        checked.add(k)
        b=base64.b64decode(d)
        anchors,po=placements(b,c)
        seed={r[-1][3] for r in po if r[1] in anchors}
        cert={r[0]:r for r in po if r[-1][3] in seed}
        if orig:
            Z=W.pop(k)
        else:
            Z={r['earlierString']:max(0,r['earlierString']-359) for r in P[k]}
        for z,a in sorted(Z.items()):
            C['gaps']+=1
            C['bytes']+=z-a
            p=[r for r in P[k] if r['earlierString']==z and r['code']==c]
            if len(p)!=1:continue
            p=p[0]
            if b[z:z+4]!=b'\xff\xfe\xff\0' or p['tag'] not in cert:continue
            C['sameStreamTypedFollowingPose']+=1
            q=cert[p['tag']]
            n=N[*k,q[0]]
            C['followingPoseNativePrimaryName']+=n['namedPrimary']
            C['followingPoseNativeAnyName']+=n['namedAny']
            def lead(x):
                v=b[x-20:x]
                if len(v)!=20 or v[2:]!=bytes.fromhex('00000000000000000040ffffffff00000000'):return None
                tag=int.from_bytes(v[:2],'little')
                if 0x8000<=tag<65535 and b[x-28:x-20]==bytes.fromhex('ffffffff008d2700'):return tag
            tag=lead(z)
            if tag is None:continue
            C['guardedLead']+=1
            C['shiftedGuard']+=sum(lead(z+j) is not None for j in (-4,-2,2,4))
            preceding=[x for x in cert.values() if x[6]<=z-28]
            nextFace=q[-2][3]
            nextComponent=q[-1][3]
            same=(tag==nextFace,tag==nextComponent,tag==int.from_bytes(b[q[0]:q[0]+2],'little'))
            peers=tuple(sum(tag==x for x in values) for values in
                ([r[-2][3] for r in preceding],[r[-1][3] for r in preceding],
                 [int.from_bytes(b[r[0]:r[0]+2],'little') for r in preceding]))
            for j,v in enumerate(same):C[f'followingSlot{j}']+=v
            for j,v in enumerate(peers):C[f'earlierSlot{j}']+=bool(v)
            matches=[]
            for u in source[k]:
                t=b[u:u+16]
                if len(t)!=16 or t[:2]!=b[z-20:z-18]:continue
                if a<=u<z: C['typedNameOffsetInside']+=1
                ct=b.find(t,a,z)
                if ct!=-1:matches.append([u,ct])
            C['sameFullTypedNameCopies']+=len(matches)
            used.add(h)
            out.append([h,i,c,z,q[0],list(same),list(peers),len(preceding),matches])
assert not W
print(json.dumps(dict(mode=mode,checkedStreams=len(checked),guardedFiles=len(used),counts=dict(C),rows=sorted(out)),sort_keys=True,separators=(',',':')))
