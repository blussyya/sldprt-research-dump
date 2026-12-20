"""Read the typed schema and detail-folder names against archived references."""
import base64,bisect,collections as C,hashlib,json,lzma,re,struct,sys
from pathlib import Path
S=Path(sys.argv[1]).resolve()
mode=sys.argv[2]
sys.path.insert(0,str(S/'EXP191'))
from manager import manager,headers,string
ORIGINAL=json.load(lzma.open(S/'EXP186/atlas.json.xz'))
REF=b'\xff\xff\x01\x00\x12\x00moSwiftSchemaRef_c'
SCHEMA=b'\xff\xff\x01\x00\x0f\x00moSwiftSchema_c'
NODE=b'\xff\xff\x01\x00\x0c\x00moNodeName_c'
FOLDER=b'\xff\xff\x01\x00\x10\x00moDetailFolder_c'
W=b'\xff\xfe\xff'
TAG=b'\x03\x80'
SWIFT=re.compile(r'SWIFT/Config-?(\d+)-Schema(\d+)$',re.I)
ct=C.Counter();out=[]
for line in sys.stdin:
 h,c,rs=json.loads(line)
 if (mode=='original')!=(h in ORIGINAL):continue
 d={n.lower():(i,base64.b64decode(v))for i,n,v in rs}
 sw={tuple(map(int,m.groups())):(i,b)for n,(i,b)in d.items()if (m:=SWIFT.fullmatch(n))}
 if not sw:continue
 cl=d.get('cmgr',d.get('contents/cmgr'))
 hl=d.get('cmgrhdr2',d.get('contents/cmgrhdr2'))
 scope=[]
 hd={}
 if cl and hl:
  try:
   scope=manager(cl[1]);hd={r[4]:r for r in headers(hl[1],c)[0]}
  except (AssertionError,IndexError,struct.error,UnicodeError):
   ct['managerRefused']+=1
 st=[r[0] for r in scope]
 refs=C.defaultdict(list)
 if cl:
  b=cl[1]
  for m in re.finditer(re.escape(REF),b):
   a=m.start()
   j=bisect.bisect_right(st,a)-1
   if j<0:continue
   owner=scope[j][3]
   if owner not in hd or scope[j][4]!=hd[owner][6]:continue
   p=m.end()
   if not b.startswith(W,p):continue
   z,v=string(b,p)
   if z+12>len(b)or (j+1<len(st)and z>=st[j+1]):continue
   refs[owner].append([cl[0],a,p,z,b[p:z]])
 for (cfg,serial),(i,b) in sw.items():
  ct['streams']+=1
  ct['sameNumericConfiguration']+=cfg in hd
  if not b.startswith(struct.pack('<I',c)+SCHEMA+NODE+W):continue
  p=4+len(SCHEMA)+len(NODE)
  z,label=string(b,p)
  if not label:continue
  ct['typedPrefix']+=1
  owners=[x[:-1]for x in refs[cfg]if x[-1]==b[p:z]]
  strict_folder=b.startswith(FOLDER+TAG+W,z+28)
  ct['typedFolder']+=strict_folder
  f0=z+28
  f1=f0+len(FOLDER)
  q,end=None,None
  exact_name_controls=0
  if strict_folder:
   q=f1+2
   end,s=string(b,q)
   if s:ct['nonemptyFolderName']+=1
   near=[d for d in (-4,-2,2,4)if b.startswith(FOLDER+TAG+W,f0+d)]
   exact_name_controls=sum(b.startswith(W,q+d)for d in (-4,-2,2,4))
   ct['shiftedFolderClass']+=len(near)
   ct['shiftedFolderName']+=exact_name_controls
  ct['atLeastOneSameScopeManagerCopy']+=bool(owners)
  ct['sameScopeManagerCopies']+=len(owners)
  ct['outsideOtherSchemaName']+=sum(x[-1]==b[p:z]for k,v in refs.items()if k!=cfg for x in v)
  ct['firstEmptyCString']+=b[z+16:z+20]==W+b'\0'
  out.append(dict(h=h,s=i,code=c,bytes=len(b),schema=serial,config=cfg,
             digest=hashlib.sha256(b).hexdigest(),scope=owners,managerDigest=cl and hashlib.sha256(cl[1]).hexdigest(),name=[p,z],
             preFolderEmpty=[z+16,z+20]if b[z+16:z+20]==W+b'\0' else None,
             folder=[f0,f1,q,end]if strict_folder else None))
print(json.dumps(dict(counts=ct,rows=sorted(out,key=lambda a:(a['h'],a['s']))),sort_keys=True,separators=(',',':')))
