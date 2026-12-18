from pathlib import Path
import collections,json,re,struct,sys
P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{i}') for i in (183,203,226)]
from arrays import inputs
from feature_nodes import candidates,features_tag
S=bytes.fromhex('7dc39425ad49b254')*2
H=re.compile(rb'\x00\xff{16}')
C=collections.Counter()
out=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 C['files']+=1
 for s in f['streams']:
  if s['type']!='Config-N-ResolvedFeatures':continue
  C['streams']+=1
  b=s['data']; R=[]
  for m in H.finditer(b):
   a=m.start()-46
   if a<4 or a+122>len(b) or b[a+106:a+122]!=S:continue
   t,w=struct.unpack_from('<2H',b,a)
   if min(t,w)<0x8000 or b[a+4:a+11]!=bytes.fromhex('02000000000000') or b[a+19:a+47]!=bytes(28):continue
   A,B=struct.unpack_from('<2I',b,a+11)
   border,count=struct.unpack_from('<2H',b,a-4)
   k=struct.unpack_from('<H',b,a+84)[0];K=struct.unpack_from('<H',b,a+99)[0]
   if A!=B or not 1<=A<=3000 or border<0x8000 or not(1<=count<8) or k<0x8000 or not 1<=K<12:continue
   if b[a+63:a+84]!=bytes(21):continue
   stop=b.find(struct.pack('<2H',border,0),a+122,min(a+650,len(b)))
   if stop<0:continue
   C['bodyCarrier']+=1
   try:owners=[q for q in candidates(b,features_tag(b)) if q[0]<a]
   except (AssertionError,struct.error,UnicodeError): owners=[]
   owner=owners[-1] if owners else None
   F=[]
   for p in range(a+122,stop-20):
    t,c,fr,doc,oid,stamp,key=struct.unpack_from('<4H3I',b,p)
    if t>=0x8000 and c==0 and fr>=0x8000 and 0x30000000<stamp<0x70000000 and 1<=oid<5000 and 0<=key<25000:
     F.append([p,t,fr,doc,oid,stamp,key])
   C['nameCountCloses']+=len(F)==K
   R.append([a,stop,border,count,k,K,owner,A,F])
  if R:out.append([f['sha'],f['version'],s['id'],R])
print(json.dumps(dict(counts=C,rows=out)))
