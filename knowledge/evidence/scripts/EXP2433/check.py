from collections import Counter
from pathlib import Path
from base64 import b64decode
from hashlib import sha256
from struct import unpack_from
import json,lzma,re,sys,zlib

S=Path(sys.argv[1]); mode=sys.argv[2]
sys.path.insert(0,str(S/'EXP562'))
from naming_frames import anchor_links,LINK,naming
H=lambda b:sha256(b).hexdigest()
old=json.loads((S/'EXP1682/proof.json').read_bytes())['streams']
D={r['h']:r for r in old}
used={}
for n in (1682,2110):
    base=S/f'EXP{n}'
    obj=json.load(lzma.open(base/'delta.json.xz')) if n==1682 else json.loads((base/'delta.json').read_bytes())
    for h,i,j,rows in obj:
        used.setdefault((h[:8],i,j),[]).extend((a,z)for a,z,*_ in rows)
proof=json.loads((S/'EXP2430/original.json').read_bytes())
for q in proof['original']+[proof['createdPair']]:
    used.setdefault((q['h'][:8],q['i'],q['j']),[]).append((q['a'],q['z']))
leftover=[(r['h'],r['i'],r['j'],a,z) for r in old for a,z,*_ in r['gaps']]
size=sum(sum(not any(x<=v<y for x,y in used.get((h[:8],i,j),()))for v in range(a,z))for h,i,j,a,z in leftover)
assert size==319
E=bytes.fromhex('ffff01001400')+b'moEndFaceSurfIdRep_c'
shifts=(-4,-2,2,4)
C=Counter();results=[]
def key_section(b,p,extra):
    if p<24 or b[p+18:p+18+len(E)]!=E:return
    n=naming(b,p-8)
    if not n or not(0<n[2]<65536 and 700000000<=n[3]<=2200000000):return
    if b[p+8:p+18]!=b'\x02'+bytes(9):return
    if extra and (b[p-16:p-8]!=bytes.fromhex('0300000000000000') or b[p-24:p-16]!=b[p:p+8]):return
    return n
def offset_controls(a,b,p,q,width):
    return [[a[p+d:p+width+d]==b[q:q+width],a[p:p+width]==b[q+d:q+width+d]] for d in shifts]

for line in sys.stdin:
    t=json.loads(line)
    if mode=='net':
        C['streams']+=1
        for j,r in enumerate(t['blocks']):
            b=b64decode(r,validate=True)
            C['blocks']+=1
            for hit in re.finditer(re.escape(E),b):
                p=hit.start()-18
                C['literalEndFace']+=1
                k=key_section(b,p,False)
                if not k:continue
                C['checkedFollowingName']+=1
                if not key_section(b,p,True):continue
                C['fullLeftFlank']+=1
                steps=[bool(key_section(b,p+d,True))for d in shifts]
                C['shifted']+=sum(steps)
                results.append([t['h'],t['i'],j,p,H(b),steps])
        continue
    h,c,rows=t
    r=D.pop(h)
    by={n:(i,b64decode(x,validate=True)) for i,n,x in rows}
    i,raw=next((i,x)for n,(i,x)in by.items() if n.rsplit('/',1)[-1]=='VisualStates__ZLB')
    a,z=r['compressed']; d=zlib.decompressobj(); b=d.decompress(raw[a:z],r['expanded']+1)
    assert i==r['i'] and H(raw)==r['streamHash'] and H(b)==r['expandedHash'] and d.eof and not (d.unused_data or d.unconsumed_tail) and raw[z:]==bytes(8)
    for a,z,*_,digest in r['gaps']:
        assert H(b[a:z])==digest
        C['retainedGaps']+=1
    if not h.startswith('e1f38af5'):continue
    k=key_section(b,2076,True)
    j,s=by['Config-0']
    q=key_section(s,6521,True)
    assert all(not (2060<z and a<2076) for a,z in used.get((h[:8],i,r['j']),()))
    assert k and q and k[2:]==q[2:] and b[2076:2120]==s[6521:6565]
    copies=[n for n in range(17) if b[2076-n:2120]==s[6521-n:6565]]
    assert copies==[0,1]
    leads=[d for d in shifts if key_section(b,2076+d,True) or key_section(s,6521+d,True)]
    iRF,rf=by['Config-0-ResolvedFeatures']
    _,matches=anchor_links(rf,{k[2]})
    own=[p for p in sorted(matches) if LINK.unpack_from(rf,p)[2:]==k[2:]]
    assert own and not leads
    alternatives=[list(x)for x in offset_controls(b,s,2076,6521,44)]
    assert not any(any(x)for x in alternatives)
    C['sameArchiveRightCopy']+=1
    results.append(dict(h=h,i=i,j=r['j'],expanded=r['expandedHash'],target=2076,source=6521,sourceSlot=j,
                        sourceDigest=H(s),typedRFSlot=iRF,typedRFOffsets=own,rfDigest=H(rf),
                        wholeBackwardsExtensions=copies,leadShiftMatches=leads,
                        earlyPairOfWordsEqual=b[2060:2068]==s[6505:6513],
                        shortWordDifferences=[x!=y for x,y in zip(
                            unpack_from('<4H',b,2068),unpack_from('<4H',s,6513))],
                        rightShifts=alternatives))
if mode=='original':assert not D and C['retainedGaps']==11
print(json.dumps(dict(staticExpandedVisualOutside=size,counts=C,rows=sorted(results,key=str)),sort_keys=True,separators=(',',':')))
