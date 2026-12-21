"""Check the saved world corner before an ordinary counted face-plane declaration."""
import base64,collections,json,math,struct,sys
from fractions import Fraction
from hashlib import sha256
from pathlib import Path

S=Path(sys.argv[1]);A=Path(sys.argv[2])
d=dict(struct=struct,math=math)
s=(S/'EXP1921/pose.py').read_text()
exec(s[s.index('def u16('):s.index('for line in sys.stdin:')],d)
left=d['left']
s=(S/'EXP226/face_poses.py').read_text()
ns=dict(struct=struct,math=math,EPS=1e-12,I=(1.,0.,0.,0.,1.,0.,0.,0.,1.))
exec(s[s.index('def dot('):s.index('def main(')],ns)
pose=ns['pose']
sys.path[:0]=[str(S/f'EXP{k}')for k in (1245,)]
from check_face_plane_box_corner import placements, sibling_naming
D=collections.defaultdict(list)
for h,c,i,a,z in json.loads(A.read_bytes())['rows']:D[h,c,i].append((a,z))
C=collections.Counter()
rows=[];out=[]
FACE=b'\xff\xff\x01\x00\x12\x00moFaceRefPlnData_c'
def same(o,n,axes,xy):
    return tuple(o[k]+axes[0][k]*xy[0]+axes[1][k]*xy[1]for k in range(3))
def raw(v):return struct.pack('<3d',*v)
for l in sys.stdin:
 h,c,rr=json.loads(l)
 for i,n,v in rr:
  if not n.endswith('ResolvedFeatures'):continue
  b=base64.b64decode(v); digest=sha256(b).hexdigest()
  desired=D.pop((h,c,i),[])
  if not desired:continue
  anchor,entries=placements(b,c)
  E={(r[0],r[1]):r for r in entries if anchor.get(r[1])==r[0]}
  for a,z in desired:
   Q=dict(file=h,stream=i,code=c,gap=[a,z],rfSHA256=digest)
   C['windows']+=1
   def refuse(k):
       C[k]+=1
       out.append(dict(Q,result=k))
   P=z+len(FACE)
   ref=E.get((z,P))
   where=sibling_naming(b,ref,c) if ref else None
   rightLink=struct.unpack_from('<IIi',b,where)if where is not None else None
   C['literal component tail']+=bool(ref)
   C['right face naming field']+=rightLink is not None
   l=left(b,a)
   if not l or not b.startswith(FACE,z):
       refuse('left or right frame refused');continue
   try:o,n,flag,M,_,t,end=pose(b,P)
   except (AssertionError,struct.error,IndexError):
       refuse('pose prefix refused');continue
   U=struct.unpack_from('<4d',b,end-32)
   axis=[M[k::3] for k in range(3)]
   if math.dist(n,axis[2])>1e-12 or math.dist(t,tuple(-sum(x*y for x,y in zip(o,v)) for v in axis))>1e-12 or not (U[0]>U[1] and U[2]>U[3]):
       refuse('pose axes or ordered bounds refused');continue
   depth=32 if c==4700 else 34 if c<=12000 else 38
   at=z-depth
   if at-24<a or any(b[at-24:at])or b[at+24:z]!=bytes([4])+bytes(depth-25):
       refuse('corner tail guard refused');continue
   point=struct.unpack_from('<3d',b,at)
   live=all(x==0 or 1e-30<=abs(x)<100 for x in point)and any(point)
   if not live:
       refuse('no finite nontrivial point');continue
   combos=[(U[1],U[2]),(U[0],U[2]),(U[0],U[3]),(U[1],U[3])]
   opts=[same(o,n,axis,xy) for xy in combos]
   rb=raw(point)
   bits=[rb==raw(x)for x in opts]
   frac=[tuple(Fraction(o[k])+Fraction(axis[0][k])*Fraction(xy[0])+Fraction(axis[1][k])*Fraction(xy[1])for k in range(3))for xy in combos]
   rbits=[tuple(map(Fraction,point))==q for q in frac]
   shift=[b[at+d:at+d+24]==raw(opts[0]) for d in (-8,-4,-2,2,4,8)]
   if bits[0] and (any(bits[1:])or any(shift)):
       refuse('ambiguous corner or displaced copy');continue
   C['finite bounded corners']+=1
   C['exact evaluation words']+=bits[0]
   C['exact rational source values']+=rbits[0]
   C['near not exact']+=not bits[0] and math.dist(point,opts[0])<=1e-9
   C['alternate corner exact']+=sum(bits[1:])
   out.append(dict(Q,result='bounded',pointAt=at,poseAt=P,leftFeature=l[0],leftStamp=l[1],boxEnd=end,
                   exactInverseBits=bits[0],rationalExact=rbits[0],nearNotExact=not bits[0]and math.dist(point,opts[0])<=1e-9,
                   shifted=shift,alternate=bits[1:],rightLinkAt=where,rightLink=rightLink))
   if bits[0]:
       rows.append(dict(Q,pointAt=at,poseAt=P,feature=l[0],stamp=l[1],rightLink=rightLink))
assert not D
print(json.dumps(dict(counts=C,rows=rows,checks=out),sort_keys=True,separators=(',',':')))
