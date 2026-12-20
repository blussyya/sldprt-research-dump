"""Check release and date copies before the typed folder boundary."""
import collections as C,hashlib,json,lzma,struct,sys,zlib,re
from pathlib import Path
s=Path(sys.argv[2]).resolve()
atlas=json.load(lzma.open(s/'EXP186/atlas.json.xz'))
rows=C.defaultdict(list)
if sys.argv[1]=='original':
 for h,i,c,a,z in json.load(open(sys.argv[4])):
  rows[h].append((i,c,a,z))
sys.path[:0]=[str(s/'EXP210'),str(s/'EXP170')]
from names import candidates,features_tag
stats=C.Counter(); out=[]
ledger={(h,i):r for h,i,r in json.load(lzma.open(s/'EXP186/ledger.json.xz'))}
def get(raw,h,i):
 chunks=[]
 for x,y,k,*r in atlas[h][3]:
  if r and r[0]==i and k in ('deflate','stream','miniStream'):chunks.append((0 if k=='deflate' else r[1],zlib.decompress(raw[x:y],-15) if k=='deflate' else raw[x:y]))
 return b''.join(v for _,v in sorted(chunks))
def u(b,p):return struct.unpack_from('<I',b,p)[0]
def test(h,i,c,b,targets=None,date=None,file_bytes=None):
 fs=sorted(candidates(b,features_tag(b)))
 if targets is None:
  targets=[]
  for m in re.finditer(rb'\xff\xff\x01\x00(..)(moSurfaceBodyFolder_c|moInkMarkupFolder_c)',b):
   if struct.unpack('<H',m[1])[0]!=len(m[2]):continue
   z=m.start()
   for width in (163,183,187):
    if z>=width:targets.append((z-width,z))
 else:
  ii,=[i for i,(typ,_,_) in enumerate(atlas[h][4]) if typ=='History']
  hist=get(file_bytes,h,ii)
  # History date is the low 24 bits of the last checked date-code word.
  date=[u(hist,v-4)&0xffffff for _,v,l,*_ in ledger[h[:8],ii] if l=='dateCodes'][-1]
 for a,z in targets:
  if z-a not in (163,183,187):continue
  owner=next((n for x,_,_,n in reversed(fs) if x<a),None)
  if not owner or not owner.endswith('___EndTag___'):continue
  if b[a:a+4]!=bytes(4) or b[a+8:a+14]!=bytes(6) or b[a+14:a+18]!=bytes([1,0,0,0]):continue
  if u(b,a+38)!=u(b,a+4)+2:continue
  stats['scoped']+=1
  cases=((49,4),(57,12),(61,4),(69,12))
  yes=[(d,k) for d,k in cases if u(b,a+d)==c and u(b,a+d+k)==date]
  shift=[shift for shift in (-4,-2,2,4) if any(u(b,a+d+shift)==c and u(b,a+d+k+shift)==date for d,k in cases)]
  stats['shifted']+=len(shift)
  if len(yes)!=1:continue
  d,k=yes[0]
  stats['accepted']+=1
  out.append([h,i,c,a,z,d,k,shift])

if sys.argv[1]=='net':
 import base64
 for line in sys.stdin:
  h,i,c,b,date=json.loads(line)
  if date:
   try:test(h,i,c,base64.b64decode(b),date=1000*date['year']+date['day'])
   except (AssertionError,IndexError,UnicodeError,ValueError,struct.error):stats['unreadable']+=1
else:
 for f in Path(sys.argv[3]).rglob('*'):
  if f.suffix.lower()!='.sldprt' or 'not-a-part' in f.parts:continue
  raw=f.read_bytes();h=hashlib.sha256(raw).hexdigest()
  by=C.defaultdict(list)
  for i,c,a,z in rows.pop(h,[]):by[i,c].append((a,z))
  for (i,c),targets in by.items():
   test(h,i,c,get(raw,h,i),targets,file_bytes=raw)
 assert not rows
print(json.dumps({'counts':stats,'rows':sorted(out)},separators=(',',':'),sort_keys=True))


