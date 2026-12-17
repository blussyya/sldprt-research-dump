"""EXP-416. Read coincident relation helper arrays with zero marker words."""
import collections,gzip,hashlib,json,re,struct,sys,math
from pathlib import Path
B=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(B/'EXP193')]
from relations import inputs,relation,u16,u32
from collections import Counter
MARK=re.compile(rb'(?=\xff\xff\xff\xff)')
FF=bytes([255])*4
def tg(b,p,expected,can_null):
 t=u16(b,p)
 if t==0 and can_null:return p+2,t,None
 if t==65535:
  v,n=struct.unpack_from('<HH',b,p+2)
  assert v==1 and b[p+6:p+6+n]==expected
  return p+6+n,t,expected.decode()
 assert 0x8000<=t<65535
 return p+2,t,None
def read(b,p,code):
 assert b[p+8:p+12]==FF
 opts=[]
 for off in (26,28,29):
  kind,state,flag,f0,sig=struct.unpack_from('<IHHHh',b,p+off)
  if 1<=kind<=85 and (state==2 or (kind==27 and state==6)) and sig==-2:
   opts.append((off,kind,state,flag,f0))
 if len(opts)!=1:raise ValueError
 off,kind,state,flag,_=opts[0];a=p+off+(16 if off==26 else 14)
 hs=[]
 for _ in range(2):
  t=u16(b,a); a+=2;decl=None
  if t==65535:
   schema,n=struct.unpack_from('<HH',b,a);a+=4
   assert schema==1 and 0<n<=64
   decl=b[a:a+n].decode();a+=n
   assert re.fullmatch(r'sg[A-Za-z_0-9]*Handle[A-Za-z_0-9]*',decl)
  else:
   assert 0x8000<=t<65535
  assert b[a+2:a+6]==FF
  if code>=7000:assert u32(b,a+6)==0
  hs.append([t,u16(b,a),decl])
  a+=10 if code>=7000 else 6
 if b[a+8:a+16]==FF*2:
  return a+40,kind,off,hs,state,None
 assert kind in (9,62) and code>=11000
 p0=a; left=u16(b,a); right=u16(b,a+2);a+=4
 assert (left,right) in ((1,1),(2,1)) if kind==62 else (left,right)==(0,0)
 ar=a; a,at,kind0=tg(b,a,b'suObArray',False)
 mid=a
 assert u16(b,mid)==2
 a+=2; items=[]
 for _ in range(2):
  x=a;a,t,h=tg(b,a,b'sgDimEntityHelpData_c',True)
  q=a
  if t:
   val=struct.unpack_from('<dd',b,a)
   assert all(math.isfinite(x) for x in val)
   a+=16
   assert u16(b,a)==(1 if kind==62 else 0)
   a+=2
  else:val=None
  items.append([x,q,a,t,val,h])
 tail=a
 assert u16(b,tail)==(3 if kind==62 else 0)
 assert b[tail+2:tail+10]==FF*2
 return tail+34,kind,off,hs,state,[p0,ar,mid,tail,items,kind0,at]
def main(root,maps,out):
 counts=Counter()
 variants=Counter()
 rows=[]
 raw=[]
 for f in inputs(root,maps):
  d,code=f['sha'],f['version']
  for s in f['streams']:
   if s['type']!='Config-N-ResolvedFeatures':continue
   i,b=s['id'],s['data']
   seq={};extra={}
   for m in MARK.finditer(b):
    a=m.start()-8
    if a<2 or a+86>len(b):continue
    try:
     q,k,off,hs=relation(b,a,code,2)
     assert b[q-32:q-24]==FF*2
     seq[a]=[q,k,off,hs]
     continue
    except (AssertionError, IndexError, ValueError,struct.error):
     pass
    try:
     q,k,off,hs,st,help=read(b,a,code)
     if st!=2 or help is not None:
      seq[a]=[q,k,off,hs]
      extra[a]=[st,help]
    except (AssertionError, IndexError, ValueError,struct.error):
     pass
   if not extra:continue
   ends={r[0] for r in seq.values()}
   seen=set()
   for a in sorted(seq):
    if a in ends or a in seen:continue
    p=a;rs=[];special=[]
    while p in seq and p not in seen:
     seen.add(p)
     q,k,off,hs=seq[p]
     rs.append([p,q,k,off,hs])
     if p in extra:special.append([p,q,k,*extra[p]])
     p=q
    if not any(v[2]==9 and v[-1] is not None for v in special):continue
    counts['runsWithVariant']+=1
    aids=[v[-1] for v in special if v[2]==9 and v[-1] is not None]
    if not any(h[-2]=='suObArray' for h in aids) or not any(
         item[-1]=='sgDimEntityHelpData_c' for h in aids for item in h[4]):
     counts['withoutLiteralHelperControls']+=1
     continue
    if u16(b,a-2)!=len(rs):
     counts['countMismatch']+=1
     continue
    p3=p;third=[]
    try:
     n=u16(b,p3);p3+=2
     assert n<=100
     for _ in range(n):
      q,k,off,hs=relation(b,p3,code,3)
      third.append([p3,q,k,off,hs]);p3=q
     assert b[p3:p3+10]==bytes(10)
     assert u16(b,p3+10)>=0x8000
    except (AssertionError, IndexError, ValueError,struct.error):
     counts['laterFieldsMismatch']+=1;continue
    counts['listsVerified']+=1
    counts['pairRecords']+=len(rs)
    counts['followingThreeEntityRecords']+=len(third)
    counts['newBoundedBytes']+=p3-(a-2)
    for v in special:
     variants[v[2]]+=1
    for row in special:
     if row[-1]:
      for item in row[-1][4]:
       if item[-2] is not None:
        counts['nonNullHelpers']+=1
        counts['helperSecondZero']+=item[-2][1]==0
       item[-2]=None  # Keep bounds and class tags, not model-dependent helper values.
    raw.append([d,i,code,a-2,a,p,p3,rs,third,special])
    rows.append([d[:8],i,code,a-2,p,p3,len(rs),len(third),special])
 body=json.dumps(sorted(raw),separators=(',',':')).encode()
 out.write_bytes(gzip.compress(body,mtime=0))
 print(json.dumps(dict(counts=counts,variants=variants,lists=rows,
                       rangesSHA256=hashlib.sha256(body).hexdigest()),indent=2,sort_keys=True))


if __name__=='__main__':
 main(*map(Path,sys.argv[1:]))
