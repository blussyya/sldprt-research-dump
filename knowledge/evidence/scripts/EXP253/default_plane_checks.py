"""EXP-253. Compare two copies of each default plane and display rectangle."""
import gzip, hashlib, struct, json, sys, collections, math
from pathlib import Path
B=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(B/'EXP225'),str(B/'EXP250'),str(B/'EXP203')]
from placements import close,transpose
from header_logs import declare
from folder_boundaries import inputs, features_tag, string, common, u16, u32
from feature_nodes import candidates
from child_lists import candidates2

def decl(s):
 b=s.encode();return struct.pack('<HHH',65535,1,len(b))+b
DEF=decl('moDefaultRefPlnData_c'); ORI=decl('moOriginProfileFeature_c')
I=(1.,0.,0.,0.,1.,0.,0.,0.,1.)
stat=collections.Counter();widths=collections.Counter();rows=[];fail=[]
scope={(d,i):(code,a,p,e,x,z) for d,i,code,k,n,a,p,e,x,mid,z,_ in json.load(gzip.open(sys.argv[3])) if k=='moRefPlane_c'}
def data(b,p):
 orig,nrm=struct.unpack_from('<3d',b,p),struct.unpack_from('<3d',b,p+24)
 q=p+49
 flag=b[p+48]
 assert flag in (0,1)
 M=struct.unpack_from('<9d',b,q) if flag else I
 q+=72 if flag else 0
 v=struct.unpack_from('<3d',b,q)
 return q+24,orig,nrm,M,v,flag
def lw_poses(b,code):
 base=92
 X=declare('gcXhatch_c')
 LW=declare('moLWPlaneNodeData_c')
 assert b.startswith(X,base)
 base,_=string(b,base+len(X))
 base+=40 if code>=11000 else 28
 n=u16(b,base); p=base+2
 d={}
 repeat=None
 for i in range(n):
  if i==0:
   assert b.startswith(LW,p)
   p+=len(LW)
  else:
   tag=u16(b,p)
   assert tag>=0x8000 and tag<0xffff and (repeat is None or repeat==tag)
   repeat=tag;p+=2
  p,t=string(b,p);p,_=string(b,p)
  assert t=='moRefPlane_c'
  ident=u32(b,p)
  z=(struct.unpack_from('<3d',b,p+12),struct.unpack_from('<3d',b,p+36),
     struct.unpack_from('<9d',b,p+140),struct.unpack_from('<3d',b,p+220),
     struct.unpack_from('<4d',b,p+264),struct.unpack_from('<3d',b,p+60))
  p,_=string(b,p+296)
  assert ident not in d
  d[ident]=z
 return d
for f in inputs(*map(Path,sys.argv[1:3])):
 sha,code=f['sha'],f['version']
 pps={}
 for s in f['streams']:
  if s['type']=='Config-N-LWDATA':
   try:pps[s['name'].rsplit('-',1)[0].lower()]=lw_poses(s['data'],code)
   except (AssertionError, ValueError, IndexError, struct.error):pass
 for s in f['streams']:
  key=sha,s['id']
  if key not in scope:continue
  sc,a,p,term,x,z=scope[key]
  b=s['data']
  pp=pps.get(s['name'].rsplit('-',1)[0].lower(),{})
  O=b.find(ORI,z+len(DEF))
  if O<0:
   stat['missingOriginDecl']+=1
   continue
  node=features_tag(b)
  C=[(a,q,i) for a,q,i,n in candidates(b,node) if z<a<O and 0<i<0x80000000]
  stat['inputGroups']+=1
  if len(C)!=2:
   stat['notThreeNodes']+=1
   continue
  tp=[]
  try:
   c=(u16(b,C[0][0]-2),u16(b,C[1][0]-2));assert c[0]==c[1] and 0x8000<=c[0]<0xffff
   q0,_=string(b,p+2)
   B=[(a,q0+12,u32(b,q0+8)),*C]
   d=[data(b,z+len(DEF))]
   cuts=[z+len(DEF)]
   tag=None
   for j,(a,q,ident) in enumerate(C):
    stop=C[j+1][0] if j+1<len(C) else O
    opt=list(candidates2(b,q,stop,code));assert len(opt)==1
    e=opt[0][4]+common(code)
    w=140 if code<6000 else 142 if code==6000 else 146 if code<13000 else 150
    e+=w
    assert 0x8000<=u16(b,e)<0xffff
    if tag is not None:assert tag==u16(b,e)
    tag=u16(b,e)
    cuts.append(e+2);d.append(data(b,e+2))
   for (a,_,i),at,stop,geom in zip(B,cuts,[C[0][0]-2,C[1][0]-2,O],d):
    stop0,origin,normal,m,v,flag=geom
    want=88 if code<=6000 else 90 if code<12000 else 96
    assert stop==stop0+want
    assert all(math.isfinite(h) for h in (*origin,*normal,*m,*v))
    assert abs(math.hypot(*normal)-1)<=1e-12
    e=(None,)*10
    if i in pp:
     o,n,lw,t,lim,ctr=pp[i]
     params=struct.unpack_from('<4d',b,stop0+9)
     c=struct.unpack_from('<3d',b,stop0+56)
     u,v0=(params[0]+params[1])/2,(params[2]+params[3])/2
     xp=tuple(c[j]+m[3*j]*u+m[3*j+1]*v0 for j in range(3))
     e=(close(o,origin),close(n,normal),close(lw,m),close(transpose(lw),m),close(t,v),
        close(lim,params),close(ctr,xp),close(ctr,c),not close(xp,c),
        close(ctr,tuple(c[j]+m[j]*u+m[3+j]*v0 for j in range(3))))
    tp.append([i,at,stop0,stop,flag,stop-stop0,e])
   stat['groupsClosed']+=1
   for r in tp:
    widths[code,r[5],r[4]]+=1
    idx,at,stop0,stop,flag,width,e=r
    stat['dataRecords']+=1
    stat['lwComparable']+=e[0] is not None
    for label,match in zip(['origin','normal','rotation','transpose','displacement','limits','adjustedCenter','unadjustedCenter','asymmetric','transposedCentered'],e):
     stat['lw.'+label]+=match is True
   rows.append([sha,s['id'],code,*tp])
  except (AssertionError, ValueError, IndexError, struct.error) as e:
   fail.append([sha[:8],s['id'],code,a,z,O,str(e)])
data=json.dumps(rows,separators=(',',':')).encode()
Path(sys.argv[4]).write_bytes(gzip.compress(data,mtime=0))
print(json.dumps(dict(stats=stat,widths=[[k[0],k[1],k[2],n] for k,n in sorted(widths.items())],
                      failures=fail,rangesSHA256=hashlib.sha256(data).hexdigest()),indent=2,sort_keys=True))
