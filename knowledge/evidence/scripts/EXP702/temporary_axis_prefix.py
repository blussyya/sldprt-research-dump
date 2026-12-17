"""Check predicted component and topology prefix offsets."""
from collections import Counter,defaultdict
from pathlib import Path
import json,re,struct,sys
P=Path(__file__).resolve().parent.parent
sys.path[:0]=[str(P/f'EXP{x}') for x in (183,191,203,268,302,567)]
from arrays import inputs
from component_face_spans import width,WRAPPER
from standalone_topology_prefixes import prefix
from topology_naming_rows import naming

W=defaultdict(list);C=Counter();B=Counter();R=[]
for r in json.load(open(sys.argv[3]))['rows']:W[r[0],r[1]].append(r)
def short(b,p):return 0x8000<=struct.unpack_from('<H',b,p)[0]<0xffff
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'],f['version']
 for s in f['streams']:
  i,b=s['id'],s['data']
  for r in W[d,i]:
   a,x=r[4:6]
   declared=b.startswith(WRAPPER,x)
   k=x+(len(WRAPPER) if declared else 2)
   p=k+2
   begin=(declared or short(b,x)) and short(b,k) and b[p:p+2]==bytes.fromhex('0200')
   C['literal']+=1
   C['nestedLiteral']+=declared
   C['ordinaryComponentStart']+=begin
   q=p+width(c)
   hits=[]
   for delta in (0,1,9,12):
    end=q+delta
    if not begin or not short(b,end) or not prefix(b,end+2):
     continue
    key=naming(b,end+40)
    C['predictedPrefixShape']+=1
    C['namedShape']+=bool(key)
    C['verifiedShiftControl']+=sum(bool(prefix(b,end+2+v)) for v in (-2,2))
    B[c,delta,declared]+=1
    hits.append([delta,end,end+2,key,b[end-1]])
   C['singleGuardedPrefix']+=len(hits)==1
   R.append([d[:8],i,c,a,x,q,begin,declared,hits])
print(json.dumps(dict(counts=C,byRelease=[[*k,n] for k,n in B.most_common()],rows=sorted(R)),indent=2))
