from collections import Counter,defaultdict
import json,math,re,struct,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(P/f'EXP{i}') for i in (183,203)]
from arrays import inputs
from feature_nodes import candidates,features_tag,xml

name=b'mo3DProfileFeature_c'
LITERAL=b'\xff\xff'+struct.pack('<HH',1,len(name))+name
M=bytes.fromhex('ffffffffffffffff000080bf')
C=defaultdict(Counter)
R=[]
for f in inputs(*map(Path,sys.argv[1:3])):
 d,c=f['sha'][:8],f['version']
 kw=next((s for s in f['streams'] if s['type'] in ('KeyWords','KeyWords__ZLB')),None)
 if not kw:continue
 tags={(int(n.get('id')),n.get('Name')):n.tag for n in xml(kw) if n.get('id') and n.get('Name')}
 for s in f['streams']:
    if s['type']!='Config-N-ResolvedFeatures':continue
    b=s['data'];i=s['id']
    profiles=[m.end() for m in re.finditer(re.escape(LITERAL),b)]
    if not profiles:continue
    try:nodes=sorted((a,j,tags[j,v]) for a,_,j,v in candidates(b,features_tag(b)) if (j,v) in tags)
    except (AssertionError,UnicodeError,struct.error):continue
    for a in profiles:
     witness=[j for p,j,k in nodes if p==a and k=='Sketch']
     if len(witness)!=1:continue
     feat=witness[0]
     z=next((p for p,_,_ in nodes if p>a),len(b))
     marks=[m.start()+a for m in re.finditer(re.escape(M),b[a:z])]
     S=C[c]
     S['profiles']+=1
     opts=[]
     prefix=struct.pack('<d',1)+(bytes(8) if c>=11000 else b'')+struct.pack('<H',14)
     for j,p in enumerate(marks):
      tag,n,zero=struct.unpack_from('<3H',b,p-21)
      if not 0x8000<=tag<0xffff or not 1<=n<=4096 or zero or j+n>=len(marks):continue
      after=marks[j+n]-19
      count,flag=struct.unpack_from('<HI',b,after)
      if not 1<=count<=4096 or flag not in (0,65536,131072):continue
      found=[]
      for k in range(j,j+n):
       begin=marks[k]-15
       end=marks[k+1]-15 if k+1<j+n else after
       picks=[begin+o.end() for o in re.finditer(re.escape(prefix),b[begin:end]) if begin+o.end()+24<=end]
       if len(picks)!=1:break
       xyz=struct.unpack_from('<3d',b,picks[0])
       if not all(math.isfinite(v) for v in xyz):break
       pid=struct.unpack_from('<I',b,begin+6)[0]
       found.append([begin,picks[0],end,pid,xyz])
      if len(found)==n:opts.append([p-19,n,after,count,flag,found])
     S['oneCountedArray']+=len(opts)==1
     if len(opts)!=1:continue
     q=opts[0]
     S['points']+=q[1]
     S['distinctPointNumbers']+=len({v[3] for v in q[-1]})
     R.append([d,i,c,s['name'],feat,a,z,q])
print(json.dumps(dict(counts=C,rows=R),indent=2,sort_keys=True))
