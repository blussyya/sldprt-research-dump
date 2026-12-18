from collections import Counter
from pathlib import Path
import gzip,json,re,struct,sys

P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P/'EXP183'))
from arrays import inputs

W={i:(a,b,views,p,z,form) for d,i,a,b,views,p,z,form in json.load(gzip.open(P/'EXP237'/'ranges.json.gz')) if d.startswith('c613782b')}
R={r[3]:r for r in json.loads(Path(sys.argv[3]).read_text())['rows']}
checked=[]
C=Counter()
marker=b'\xff\xff\x01\x00\x0f\x00moPMarkRecord_c'
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 if not f['sha'].startswith('c613782b'):continue
 d=f['sha'][:8]; streams={s['id']:s for s in f['streams']}
 for i,(a,b,views,p,z,form) in W.items():
  cfg=streams[i]['data']
  assert form=='standard' and struct.unpack_from('<H',cfg,a)[0]==len(views)==3
  assert views[0][0]==b and cfg[b:b+6]==bytes.fromhex('ffff01001200')
  indices=[struct.unpack_from('<H',cfg,q[0])[0]&0x7fff for q in views[1:]]
  assert len(set(indices))==1 and cfg[views[1][0]+1]&128
  decl=cfg.index(marker,p,p+47+len(marker))
  assert decl==p+46
  tail=cfg[p:decl]
  fields=struct.unpack_from('<4I',tail)
  assert fields==(max(q[-1] for q in views),199,1,199) and tail[16:]==bytes(30)
  # A literal view class plus exactly its counted view instances precede the next literal class.
  inferred=indices[0]+1+len(views)
  _,f_index,c,_,start,end,next_id,_,tag,value=R[i]
  source=streams[f_index]['data']
  short=struct.unpack_from('<H',source,start+524)[0]
  saved=struct.unpack_from('<I',source,start+526)[0]
  assert short==tag==0x8000|inferred and saved==value and inferred<next_id
  checked.append([d,c,i,f_index,b,views[1][0],indices[0],len(views),p,decl,inferred,start+524,saved])
  C['configurations']+=1
  C['distinctClassesInOwnNamespace']+=inferred!=next_id
  C['shiftedClassMatches']+=sum(struct.unpack_from('<H',source,start+524+k)[0]==short for k in (-2,2))
print(json.dumps(dict(counts=C,rows=sorted(checked)),indent=2,sort_keys=True))
