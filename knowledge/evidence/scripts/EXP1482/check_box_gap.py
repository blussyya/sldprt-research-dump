import collections as C,hashlib,json,lzma,struct,sys,zlib,re
from pathlib import Path
net=sys.argv[1]=='net'
s,root,scope=map(Path,sys.argv[2:])if not net else (None,None,None)
atlas=json.load(lzma.open(s/'EXP186/atlas.json.xz'))if not net else None
rows=C.defaultdict(list)
for q in json.loads(scope.read_bytes())if not net else []:
 if (q['left'],q['right'])==('shortFeatureBox.zeroFooter','shortFeatureBox.saveCodeCopy'):
  for h,i,c,a,z in q['rows']: rows[h].append((i,c,a,z))
stats=C.Counter(); out=[]
def lead(b,a):
 if a<0 or a+28>len(b):return False
 w,flag,c=struct.unpack_from('<III',b,a)
 x,y,t,u,v,m,k,pad=struct.unpack_from('<8H',b,a+12)
 return w==c and 0<w&65535 and w>>16==1 and flag==1 and (x,y,t,v,k)==(0,1,1,2,1) and 0x8000<=u<65535 and 0x8000<=m<65535 and b[a+26:a+28]==bytes(2)

def scan(b,c):
 key=struct.pack('<I',c)+bytes(10)+bytes([1,0])
 marks=[]
 for m in re.finditer(re.escape(key),b):
  p=m.end()
  if p+52>len(b) or not 0x8001<=struct.unpack_from('<H',b,p)[0]<65535 or b[p+2:p+6]!=bytes([1,0,0,0]) or b[p+38:p+52]!=bytes(14):continue
  import math
  v=struct.unpack_from('<4d',b,p+6)
  if all(math.isfinite(x) and abs(x)<100 for x in v) and v[-1]>=1e-9:marks.append((m.start(),p+52))
 return marks

def test(h,i,c,b,targets=None):
 marks=scan(b,c)
 starts={a for _,a in marks}
 if targets is None:
  stats['boxes']+=len(marks)
  targets=[(a,z) for _,a in marks if lead(b,a) for z in [next((x for x,y in marks if a+28<=x<=a+810),None)] if z is not None]
 for a,z in targets:
  if not lead(b,a):
   stats['invalidLead']+=1
   continue
  if a not in starts or z not in {x for x,_ in marks}:
   stats['notBothBoxes']+=1
   continue
  stats['exact']+=1
  shifted=[d for d in (-4,-2,2,4) if lead(b,a+d)]
  stats['shifted']+=len(shifted)
  out.append([h,i,c,a,z,shifted])

if net:
 import base64
 for line in sys.stdin:
  h,i,c,b=json.loads(line)
  test(h,i,c,base64.b64decode(b))
else:
 for f in root.rglob('*'):
  if f.suffix.lower()!='.sldprt' or 'not-a-part' in f.parts:continue
  raw=f.read_bytes();h=hashlib.sha256(raw).hexdigest()
  by=C.defaultdict(list)
  for i,c,a,z in rows.pop(h,[]):by[i,c].append((a,z))
  for (i,c),targets in by.items():
   chunks=[]
   for x,y,k,*r in atlas[h][3]:
    if r and r[0]==i and k in ('deflate','stream','miniStream'):chunks.append((0 if k=='deflate' else r[1],zlib.decompress(raw[x:y],-15) if k=='deflate' else raw[x:y]))
   b=b''.join(v for _,v in sorted(chunks))
   test(h,i,c,b,targets)
 assert not rows
print(json.dumps({'counts':stats,'rows':sorted(out)},separators=(',',':'),sort_keys=True))

