"""EXP-252. Check the counted recent-feature items and their component references."""
import collections,gzip,json,struct,sys
from pathlib import Path
B=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(B/'EXP250'),str(B/'EXP204'),str(B/'EXP203')]
from folder_boundaries import inputs,string,u16,u32
from feature_nodes import xml,clock,candidates,features_tag
from child_lists import candidates2
def cls(n):
 b=n.encode();return struct.pack('<HHH',65535,1,len(b))+b
ITEM=cls('moHistoryFeatItemData_c');REF=cls('moCompFeature_c');STOP=cls('moSelectionSetFolder_c')
rows=[];stat=collections.Counter();fail=[];counts=collections.Counter();flags=collections.Counter()
scope={}
for sha,i,code,kind,nxt,a,p,e,x,m,z,n in json.load(gzip.open(sys.argv[3])):
 if kind=='moHistoryFolder_c' and 0<n<=100:
  scope[sha,i]=(code,a,z,n)
def reader(b,a,z,n,code,mode,predecl):
 q=a;itemTag=None;refTag=None;partTag=None;points=[]
 for i in range(n):
  t=q
  if i==0:
   if not b.startswith(ITEM,q):return None
   q+=len(ITEM)
  else:
   w=u16(b,q)
   if w<0x8000 or w>=0xffff:return None
   if itemTag is not None and w!=itemTag:return None
   itemTag=w;q+=2
  p=q
  if b[p+10:p+14]!=b'\xff'*4:return None
  q+=18
  if code>=10000:
   if not b.startswith(b'\xff\xfe\xff',q):return None
   q,_=string(b,q)
  r=q
  if i==0 and b.startswith(REF,q):
   q+=len(REF)
  else:
   w=u16(b,q)
   if i==0 and b.find(REF,0,q)<0 and not (predecl and (w&0x7fff)<u32(b,0)):return None
   if w<0x8000 or w>=0xffff:return None
   if refTag is not None and w!=refTag:return None
   refTag=w;q+=2
  parent=u16(b,q)
  if parent<0x8000 or parent>=0xffff:return None
  if partTag is not None and partTag!=parent:return None
  partTag=parent
  q+=2;s=q
  if u16(b,q)!=2:return None
  q+=mode
  if q+8>z:return None
  f1,t1=struct.unpack_from('<II',b,q); t2=q+8
  if f1>100000 or t1>2147483647:return None
  points.append([t,p,r,s,q,t2,f1,t1]);q=t2
 if q!=z:return None
 return points
for f in inputs(*map(Path,sys.argv[1:3])):
 ss={s['type']:s for s in f['streams']}
 names={int(x.get('id')) for x in xml(ss.get('KeyWords',ss.get('KeyWords__ZLB'))) if x.get('id')}
 for s in f['streams']:
  d,i=f['sha'],s['id']
  if (d,i) not in scope:continue
  code,first,start,n=scope[d,i]
  b=s['data']
  z=b.find(STOP,start)
  if z<0:stat['noSelectionBoundary']+=1;continue
  opts=[]
  pre=s['name'].removesuffix('-ResolvedFeatures').lower()
  predecl=any(x['name'].lower()==pre and REF in x['data'] for x in f['streams'])
  for w in (43,47,51,55,59,63,67,71,75,79,83):
   try:
    ok=reader(b,start,z,n,code,w,predecl)
   except (IndexError, ValueError, UnicodeError,struct.error,AssertionError):ok=None
   if ok:opts.append((w,ok))
  stat['histories']+=1
  if len(opts)!=1:
   fail.append([d[:8],i,code,n,start,z,[x[0] for x in opts]])
   stat['notClosed']+=1
   continue
  w,rr=opts[0]
  keys=set()
  for x in xml(ss.get('KeyWords',ss.get('KeyWords__ZLB'))):
   if x.get('id') and x.get('Name'):
    keys.add((int(x.get('id')), x.get('Name')))
  known=collections.defaultdict(set)
  K=[(a,z,ident) for a,z,ident,name in candidates(b,features_tag(b)) if (ident,name) in keys]
  for j,(a,z0,ident) in enumerate(K):
   lim=K[j+1][0] if j+1<len(K) else len(b)
   try:
    opt=list(candidates2(b,z0,lim,code))
   except (IndexError, ValueError, UnicodeError,struct.error,AssertionError):continue
   if len(opt)==1:
    stop=opt[0][3]
    val=clock(b,stop+46)
    if val>0:known[ident].add(val)
  stat['firstComponentClassReference']+=not b.startswith(REF,rr[0][2])
  count=0
  for a,p,r,t,u,v,f1,t1 in rr:
   stat['items']+=1
   stat['keywordId']+=f1 in names
   stat['sameNodeTime']+=t1 in known.get(f1,())
   stat['comparableNodeTime']+=bool(known.get(f1))
   stat['shiftedTimeMatch']+=t1+1 in known.get(f1,())
   stat['highTailBytesZero']+=b[t+59:u]==bytes(max(0,u-t-59))
   stat['timeMatchesDifferentNode']+=any(t1 in v for k,v in known.items() if k!=f1)
   stat['nonzeroId']+=f1!=0
   stat['nonzeroStamp']+=t1!=0
   stat['itemPrefixExact']+=b[p:p+18]==bytes.fromhex('00000100000000000040ffffffff00000000')
   stat['componentEndsZeroAfterFF']+=w>=67 and b[t+59:u]==bytes(w-59)
   if code>=10000:
    _,name=string(b,p+18)
    stat['nonemptyItemString']+=bool(name)
   flags[w,u16(b,t),u32(b,t+2)]+=1
   if w>=67:stat['component46Flag16FF']+=b[t+43:t+59]==bytes([255])*16
   count+=1
  counts[code,w]+=1
  rows.append([d,i,code,first,start,z,w,count,[r[:6] for r in rr]])
import hashlib
data=json.dumps(rows,separators=(',',':')).encode()
Path(sys.argv[4]).write_bytes(gzip.compress(data,mtime=0))
print(json.dumps({'stats':stat,'layouts':[[*k,v] for k,v in sorted(counts.items())],
                  'componentFlags':[[*k,v] for k,v in sorted(flags.items())],
                  'failures':fail,'rangesSHA256':hashlib.sha256(data).hexdigest()},indent=2,sort_keys=True))
