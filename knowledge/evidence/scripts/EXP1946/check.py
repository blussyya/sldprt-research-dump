from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import base64,json,math,re,struct,sys
s=Path(sys.argv[1]);mode=sys.argv[2];scope=Path(sys.argv[3])
sys.path[:0]=[str(s/'EXP358'),str(s/'EXP1238')]
from reference_display_runs import checked_shape
from check_display_to_legacy import layouts,history_versions
L=bytes.fromhex('ffffffff0100010001')
D=(-4,-2,2,4)
want=defaultdict(list)
if mode=='original':
    for h,c,i,a,z in json.load(scope.open())['rows']:want[h,i].append((c,a,z))
def direction(b,a):
    if a<0 or a+89>len(b) or b[a:a+9]!=L:return None
    v=struct.unpack_from('<10d',b,a+9)
    if not all(math.isfinite(x) for x in v):return None
    if not all(abs(math.hypot(*v[j:j+3])-1)<=1e-12 for j in (0,3)):return None
    return v
def angle(u,v):
    p=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]]
    return math.atan2(math.hypot(*p),sum(x*y for x,y in zip(u,v)))
C=Counter();R=[];seen=set()
prior=json.load((s/'EXP787/verified-legacy-bends.json').open())
B={q['stream']:q['rows'] for q in prior['rows']}
for line in sys.stdin:
    h,c,streams=json.loads(line)
    if mode=='net' and c not in (7000,8000):continue
    hist=set().union(*(history_versions(base64.b64decode(v)) for i,n,v in streams if n.endswith('History')))
    seen.add(h)
    for i,n,v in streams:
        if not n.endswith('-ResolvedFeatures'):continue
        b=base64.b64decode(v);dg=sha256(b).hexdigest()
        if mode=='original':
            bounds=want.pop((h,i),[])
        else:
            bounds=[(c,m.start(),m.start()+542) for m in re.finditer(re.escape(L),b) if m.start()+542<=len(b) and checked_shape(b,m.start()-324)]
        for code,a,z in bounds:
            assert code==c
            C['windows']+=1
            left=checked_shape(b,a-324)
            if not left:
                C['leftRefused']+=1;continue
            C['leftBound']+=1
            right=layouts(b,a,z,c,hist)
            if mode=='original':
                assert len(right)==1
                C['releaseBound']+=1
                C[f'prefixWidth{right[0][0]-a}']+=1
                if right[0][0]-a!=142:continue
            if v0:=direction(b,a):
                C['unitVectorPair']+=1
                shifts=[x for x in D if direction(b,a+x) is not None]
                assert not shifts
                own=[q for q in B.get(i,[]) if q[1]<=a<a+89<=z<=q[2]] if mode=='original' else []
                ref=struct.unpack_from('<d',b,a-294)[0]
                theta=angle(v0[:3],v0[3:6])
                lengths=[math.hypot(*v0[j:j+2]) for j in (6,8)]
                R.append(dict(h=h,i=i,c=c,a=a,z=z,n=n,dg=dg,
                   priorAnglePresent=1e-8<abs(ref)<math.pi+1e-9,
                   priorAngleMatches=abs(theta-ref)<=1e-9,
                   priorAngleResidual=abs(theta-ref) if 1e-8<abs(ref)<math.pi+1e-9 else None,
                   equalRadiusVectors=abs(lengths[0]-lengths[1])<=1e-9,
                   scopedOwner=[q[0] for q in own],rightChecked=len(right)==1 and right[0][0]-a==142,
                   shifts=shifts))
            else:C['vectorRefused']+=1
assert not want
print(json.dumps(dict(counts=C,filesRead=len(seen),rows=sorted(R,key=lambda q:(q['h'],q['i'],q['a']))),sort_keys=True,separators=(',',':')))
