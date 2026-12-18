from pathlib import Path
from collections import Counter
import json,struct,sys
P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P/'EXP183'))
from arrays import inputs
R={r[3]:r for r in json.loads(Path(sys.argv[3]).read_text())['rows']}
out=[]
fields=[]
C=Counter()
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 if not f['sha'].startswith('c613782b'):continue
 streams={t['id']:t for t in f['streams']}
 for i,r in R.items():
  s=streams[i];b=s['data']
  d,c,k,i,a,at,views,n,p,end,cls,t,word=r
  q=t+2
  inp=streams[k]['data']
  # The counted annotation list uses the same independently identified suObList class.
  list_tag=struct.unpack_from('<H',inp,a-4)[0]
  assert list_tag>=0x8000 and list_tag!=0xffff
  assert struct.unpack_from('<HI',b,t)==(0x8000|cls,word)
  assert b[q+4:q+66]==bytes(62)
  tag1,N,reference,tag2,Z=struct.unpack_from('<5H',b,q+66)
  assert tag1==tag2==list_tag and N==1 and Z==0 and 0<reference<0x7fff
  assert reference>word
  C['bothListCounts']+=1
  C['shiftMatches']+=sum(struct.unpack_from('<H',b,q+66+s)[0]==list_tag for s in (-2,2))
  fields += [
   [d,i,t,q,'linearPattern.markClassTag'],
   [d,i,q,q+4,'linearPattern.markLeadingWordUnknown'],
   [d,i,q+4,q+48,'linearPattern.markPrefixUnknown'],
   [d,i,q+48,q+52,'linearPattern.markEntryCount'],
   [d,i,q+52,q+66,'linearPattern.markTailUnknown'],
   [d,i,q+66,q+68,'linearPattern.objectListClassTag'],
   [d,i,q+68,q+70,'linearPattern.objectListCount'],
   [d,i,q+70,q+72,'linearPattern.objectListReference'],
   [d,i,q+72,q+74,'linearPattern.objectListClassTag'],
   [d,i,q+74,q+76,'linearPattern.objectListCount'],
  ]
  out.append([d,c,i,t,q,q+66,q+76,cls,word,list_tag,reference])
print(json.dumps(dict(counts=C,rows=sorted(out),fields=sorted(fields)),indent=2,sort_keys=True))
