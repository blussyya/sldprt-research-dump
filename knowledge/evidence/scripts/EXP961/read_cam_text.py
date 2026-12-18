import pathlib,collections,sys,struct,re,math,json
P=pathlib.Path
sys.path.insert(0,str(P(__file__).resolve().parents[1]/'EXP170'))
from names import inputs
tag=b'\xff\xfe\xff'
out=[];seen=set()
def string(b,p):
 if not b.startswith(tag,p) or p+4>len(b):return None
 n=b[p+3];a=p+4;w=1
 if n==255:
  if a+2>len(b):return None
  n,=struct.unpack_from('<H',b,a);a+=2;w=3
  if n==65535:
   if a+4>len(b):return None
   n,=struct.unpack_from('<I',b,a);a+=4;w=7
 z=a+2*n
 if z>len(b):return None
 try:s=b[a:z].decode('utf-16le')
 except UnicodeError:return None
 if any(not c.isprintable() and c not in '\t\n\r' for c in s):return None
 return (p,a,z,w,n,s)
for f in inputs(*map(P,sys.argv[1:])):
 h=f['sha']
 if h in seen:continue
 seen.add(h)
 for k in f['streams']:
  if k['type']!='GSSLMachineWorks':continue
  b=k['data']
  if len(b)<20:continue
  z0,z1,v=struct.unpack_from('<II f',b)
  at=12 if v<30 else 16
  a=string(b,at);z=string(b,a[2]) if a else None
  alt=12 if at==16 else 16
  controls=string(b,alt)
  ok=z0==z1==0 and math.isfinite(v) and (at==12 or b[12:16]==bytes(4))
  shape=ok and a and z and [a[4],z[4]]==[9,4]
  flags=collections.Counter()
  rows=[];stop=-1
  for hit in re.finditer(re.escape(tag),b):
   o=hit.start()
   if o<stop:
    flags['insideAlreadyRead']+=1
    continue
   g=string(b,o)
   if not g:
    flags['invalid']+=1
    continue
   q,p,r,w,n,s=g;stop=r
   flags['empty']+=not n
   flags['wideLength']+=w>1
   flags['decodedTexts']+=1
   flags['locatedBytes']+=r-q
   if s in ('MWActiveToolSet','MWToolStation','LinkAsmFeatName','NodeDisplayOperTree','NodeDisplayFeatTree','NodeDisplayToolTree','UseCWConfig'):flags[s]+=1
   rows.append([q,p,r,w,n])
  out.append(dict(file=h,code=f['version'],stream=k['id'],bytes=len(b),
    headerVersion=v,headerEnd=at,headerShape=bool(shape),wrongStartValid=controls is not None,first=[a[4],z[4]] if a and z else None,counts=flags,rows=rows))
print(json.dumps(dict(checkedParts=len(seen),rows=sorted(out,key=lambda r:(r['file'],r['stream']))),separators=(',',':')))
