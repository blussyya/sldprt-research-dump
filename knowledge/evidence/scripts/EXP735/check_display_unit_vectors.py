from collections import Counter,defaultdict
import json,math,struct,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P/'EXP183'))
from arrays import inputs

def raw_rows(path,style):
 data=json.loads(Path(path).read_text())['rows']
 if style=='gaps':
  for d,i,c,k,a,z,l,r in data:
   if l=='parameterDisplayTail.fourCStrings' and r=='parameterDisplayTail.favoriteShortTag':
    yield d,i,c,a,z
 elif style=='net':
  for row in data:
   if row[12]:
    yield *row[:3],row[8],row[9]
 elif style=='net-earlier':
  for row in data:
   if row[12]:
    yield *row[:3],row[8],row[9]

W=defaultdict(set)
for path,style in zip(sys.argv[3::2],sys.argv[4::2]):
 for d,i,c,a,z in raw_rows(path,style):W[d,i].add((c,a,z))
T=1e-12
C=Counter();by=defaultdict(Counter);output=[]
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d=f['sha'][:8]
 for s in f['streams']:
  b=s['data'];i=s['id']
  for c,a,z in sorted(W.pop((d,i),())):
   assert f['version']==c and z-a in (282,310)
   assert 8<=a<z<len(b)-8
   def triple(delta):
    return struct.unpack_from('<3d',b,a+delta)
   def unit(d0):
    v=triple(d0);return all(math.isfinite(x) for x in v) and abs(math.hypot(*v)-1)<=T
   expected=unit(0);v=triple(0)
   flags=[unit(j) for j in (-8,-4,-2,2,4,8)]
   C['tested']+=1;C['unit']+=expected;C['nonAxisUnit']+=expected and sum(abs(f)>T for f in v)>1
   C['zWithinOnePico']+=abs(v[2])<=T
   C['zIsExactlyZero']+=v[2]==0
   C['unitAtPreviousXY']+=abs(math.hypot(*v[:2])-1)<=T
   for j,same in zip((-8,-4,-2,2,4,8),flags):C['unitAtShift'+str(j)]+=same
   by[c,z-a]['tested']+=1
   by[c,z-a]['unit']+=expected
   if expected:output.append([d,i,c,a,a+24,z,int(sum(abs(f)>T for f in v)>1),flags])
print(json.dumps(dict(counts=C,unread=sum(map(len,W.values())),by=[[list(k),v] for k,v in sorted(by.items())],
                      rows=sorted(output)),indent=2,sort_keys=True))
