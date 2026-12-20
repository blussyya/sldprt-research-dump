import sys,hashlib,lzma,json,zlib,struct,re,collections as C
from pathlib import Path
s=Path(sys.argv[2]).resolve()
A=json.load(lzma.open(s/'EXP186/atlas.json.xz'))
W=C.defaultdict(list)
for n,l,r,q in json.load(open(sys.argv[1])):
 if l=='cnfgObjs.parameterTailUnknown' and r in ('cnfgObjs.referenceClass','configPropertyHelper.class'):
  for h,i,c,a,z in q:W[h].append((i,c,a,z,l,r))
D=C.Counter(); proof=[]
def load(p):
 return {x['file']:x for x in json.load(lzma.open(s/p))['rows']}
O=load('EXP1020/checked-own.json.xz')
V=load('EXP1022/checked.json.xz')
P=load('EXP1028/checked.json.xz')
F=struct.pack('<I',2)+bytes(6)
J=bytes.fromhex('fffeff0743004f0062006a006500630074002100')
def w(b,a):return struct.unpack_from('<H',b,a)[0]
def make_slots(b,h):
 o,v,p=O[h],V[h],P[h]
 R=o['refs']
 events=sorted([(x['at'],'part',x['feature']) for x in o['owners']]+[(x['at'],'parameter',x['feature']) for x in v['parameters']]+[(x['at'],'link',x['id']) for x in R]+[(x['at'],'helper',x['pid']) for x in p['properties']])
 idx=1;classes={};slots={}
 for a,k,val in events:
  tag=w(b,a)
  if tag==65535:
   assert k not in classes
   classes[k]=idx;idx+=1
  else:assert tag==(0x8000|classes[k])
  slots[idx]=a,k,val
  idx+=1
 assert classes['link']==p['referenceClass'] and classes.get('helper')==p['helperClass']
 return R,slots
def following(R,a):return next((q['id'] for q in R if q['at']>a),None)
for f in Path(sys.argv[3]).rglob('*'):
 if f.suffix.lower()!='.sldprt' or 'not-a-part' in f.parts:continue
 raw=f.read_bytes();h=hashlib.sha256(raw).hexdigest(); b=None
 for i,c,a,z,l,r in W.pop(h,[]):
  if b is None:
   paths=[]
   for x,y,kind,*p in A[h][3]:
    if p and p[0]==i and kind in ('deflate','stream','miniStream'):paths.append((0 if kind=='deflate' else p[1],zlib.decompress(raw[x:y],-15) if kind=='deflate' else raw[x:y]))
   b=b''.join(v for _,v in sorted(paths))
  if h not in O or h not in P or h not in V:
   D['noReplay']+=1;continue
  R,slots=make_slots(b,h)
  g=b[a:z]
  if g[36:54]!=J[:-2] or not 1<=w(g,54)<=0xff:
   D['leadRefused']+=1;continue
  end=a+56;p=end;rows=[]
  while p+14<=z and b[p+2:p+12]==F:
   num,k=w(b,p),w(b,p+12)
   v=slots.get(num)
   dst=following(R,v[0]) if v else None
   ok=bool(v and v[0]<p and k=={'part':128,'parameter':8}.get(v[1]) and dst is not None)
   src=following(R,p)
   D['packets']+=1; D['valid']+=ok; D['sameScope']+=ok and dst==src; D[h[:8]+'-same']+=ok and dst==src; D['otherScope']+=ok and dst!=src
   D['shifted']+=sum(b[p+d+2:p+d+12]==F for d in (-4,-2,2,4))
   rows.append([p,num,k,v,dst,src,ok]);p+=14
  D['exactEnd']+=p==z
  D[h[:8]+'-end']+=p==z
  D[h[:8]+'-rows']+=1
  D[h[:8]+'-mid'+str(w(g,54))]+=1
  D['nonempty']+=bool(rows)
  src=following(R,end)
  if h.startswith('289756ce') and src==21: D['active21Packets']+=len(rows)
  D['cfgActive268']+=src==268
  D['matchesPacketCount']+=len(rows)==w(g,54)
  D['matchesPartObjectCount']+=sum(k=='part' and following(R,t)==src for t,k,_ in slots.values())==w(g,54)
  D['matchesParameterObjectCount']+=sum(k=='parameter' and following(R,t)==src for t,k,_ in slots.values())==w(g,54)
  D['matchesCombinedObjectCount']+=sum(k in ('part','parameter') and following(R,t)==src for t,k,_ in slots.values())==w(g,54)
  D['params']+=sum(x[2]==8 for x in rows)
  D['parts']+=sum(x[2]==128 for x in rows)
  D['displacedPriorScope']+=sum(x[4]!=next((q['id'] for q in reversed(R) if q['at']<end),None) for x in rows)
  proof.append([h,i,c,a,z,end,p,rows])
assert not W
print(json.dumps({'counts':D,'rows':sorted(proof)},separators=(',',':'),sort_keys=True))

