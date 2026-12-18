from collections import Counter
import json,re,struct,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'EXP183'))
from arrays import inputs
from hashlib import sha256

controls={
 '24344735': (5680,33049+5630,re.compile(rb'\x2d\x80\x2b\x80\x02\x00\x00\x00'),47),
 'a4ecc6f5': (5882,324479,re.compile(rb'\xae\x80\x2d\x80\x02\x00\x00\x00'),946),
}
KEY=bytes.fromhex('7dc39425ad49b2547dc39425ad49b254')
C=Counter();out=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d=f['sha'][:8]
 if d not in controls:continue
 a,z,tag,count=controls[d]
 (s,)=[n for n in f['streams'] if n['type']=='Config-N-ResolvedFeatures']
 b=s['data']
 starts=sorted({a,*(m.start() for m in tag.finditer(b,a,z))})
 assert len(starts)==count and struct.unpack_from('<I',b,a-4)[0]==count
 series=[]
 for p,end in zip(starts,starts[1:]+[z]):
  holder=[]
  for m in re.finditer(rb'\xff\xfe\xff\x24',b[p:end]):
   j=p+m.start()
   try:text=b[j+4:j+76].decode('utf-16-le')
   except UnicodeError:continue
   if re.fullmatch(r'[0-9A-Fa-f]{8}(?:-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}',text):
    holder.append((j,text))
  assert holder
  exact=[q for q in holder if q[0]+76==end]
  C[d,'rows']+=1;C[d,'endsAtNextFaceTag']+=len(exact)==1
  for offset,_ in holder:
   C[d,'shiftedStringMarker']+=sum(b[offset+q:offset+q+4]==bytes.fromhex('fffeff24') for q in (-2,2))
  knots=[]
  for q in re.finditer(re.escape(KEY),b[p:end]):
   g=p+q.start()
   if p+20<=g:knots.append([g,struct.unpack_from('<I',b,g-4)[0]])
  series.append([p,end,[a for a,_ in holder],knots,[sha256(x.encode()).hexdigest() for _,x in holder]])
 out.append([d,f['version'],s['id'],a,z,count,series])
print(json.dumps(dict(counts=[[list(k),v] for k,v in sorted(C.items())],rows=out),indent=2,sort_keys=True))
