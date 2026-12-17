"""EXP-458. Check renamed scalar nodes without storing their names."""
from pathlib import Path
import sys,re,struct,collections as C,json,math,gzip,hashlib
S=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(S/'EXP195'))
from parameters import TAIL,NODE,CONFIG,features_tag,candidates,database,headers,keyword,NUMBER,inputs
from manager import string
printable=lambda s:all(x.isprintable() for x in s)
def generic(b,tag,code):
 key=struct.pack('<H',tag)+NODE
 for m in re.finditer(re.escape(key),b):
  i=m.end()-3
  try:q,n=string(b,i)
  except (UnicodeError,IndexError,struct.error,AssertionError):continue
  if not n or not printable(n) or len(n)>128:continue
  if b[q:q+7]!=bytes(7) or b[q+7:q+8] not in (b'\x40',b'\x50') or b[q+8:q+12]!=b'\xff'*4:continue
  extra=TAIL if code>=10000 else bytes(2)
  val=q+12+len(extra)
  if b[q+12:val]!=extra or val+19>len(b):continue
  typ='D' if re.fullmatch(r'D[0-9]+',n) else 'RD' if re.fullmatch(r'RD[0-9]+',n) else 'named'
  yield m.start(),q,val,n,typ

def check(root,maps):
 tot=C.defaultdict(C.Counter);rows=[]
 for f in inputs(root,maps):
  d,c=f['sha'],f['version']
  s={t['type']:t for t in f['streams']}
  key=s.get('KeyWords') or s.get('KeyWords__ZLB')
  H=s.get('CMgrHdr2');PMI=s.get('PMISemanticDataDB')
  dim=C.defaultdict(set)
  if PMI:
   try:
    for p in database(PMI,C.Counter())[0].values():
     if b'cadText' in p and len(p[b'dimItems'])==1:
      a=p[b'dimItems'][0]
      dim[p[b'cadText'].decode()].add((a[b'dimSubType'].decode(),a[b'value']))
   except (ValueError,struct.error,IndexError,KeyError,UnicodeError,AssertionError):pass
  try:
   if not key or not H:continue
   keys,words=keyword(key)
   active,=[r[4] for r in headers(H['data'],3400 if c==3800 else c)[0] if r[3]]
  except (ValueError,struct.error,IndexError,KeyError,UnicodeError,AssertionError):continue
  for s in f['streams']:
   Cfg=CONFIG.fullmatch(s['name'])
   if not Cfg:continue
   b=s['data']
   try:tag=features_tag(b)
   except (ValueError,AssertionError,IndexError,struct.error):continue
   scope={a:n for a,_,i,n in candidates(b,tag) if (i,n) in keys}
   events=sorted([(a,0,n) for a,n in scope.items()]+[(v[0],1,v) for v in generic(b,tag,c)])
   parent=''; flag=int(Cfg[1])==active
   for a,t,v in events:
    if t==0:
     parent=v
     continue
    p,q,off,n,trat=v
    stats=tot[trat]
    x=struct.unpack_from('<d',b,off)[0];m=struct.unpack_from('<I',b,off)[0]
    stats['nodes']+=1;stats['active']+=flag
    if not flag:
     if trat!='D':rows.append([d,s['id'],c,p,q,off,trat,False,0,False])
     continue
    k=n+'@'+parent
    pmi=dim.get(k,set())
    exactSet=set()
    for label,y in pmi:
     if y==0 or not math.isfinite(float(y)):
      continue
     if x==y:
      exactSet.add(8)
     if not label and m==y:
      exactSet.add(4)
     for shift in [-2,2]:
      x2=struct.unpack_from('<d',b,off+shift)[0]
      y2=struct.unpack_from('<I',b,off+shift)[0]
      stats[f'PMIShift{shift}']+=x2==y or not label and y2==y
    if pmi:stats['pmiNodes']+=1
    width=next(iter(exactSet)) if len(exactSet)==1 else 0
    if width:stats['pmiExact'+str(width)]+=1
    W=words.get(k,set())
    matched=False
    if W:
     stats['keywordNodes']+=1
     for raw in W:
      marker,v,deg=NUMBER.fullmatch(raw).groups()
      v=v.replace(',','.'); digits=len(v.partition('.')[2]);y=float(v)
      scales=(math.pi/180,) if deg else (.001,.0254,.01,1.)
      matched |= any(abs(x-y*t)<=t*(.5*10**-digits+1e-10) for t in scales)
    if matched:stats['keywordExactRange']+=1
    if trat!='D':
     rows.append([d,s['id'],c,p,q,off,trat,bool(pmi),width,matched])
 return tot,rows
if __name__=='__main__':
 root,maps,out=map(Path,sys.argv[1:])
 tot,rows=check(root,maps)
 data=json.dumps(sorted(rows),separators=(',',':')).encode()
 out.write_bytes(gzip.compress(data,mtime=0))
 print(json.dumps(dict(totals=tot,rangesSHA256=hashlib.sha256(data).hexdigest()),sort_keys=True,indent=2))
