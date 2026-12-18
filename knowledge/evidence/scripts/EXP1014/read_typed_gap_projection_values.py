"""Check named length nodes against the saved attachment projection."""
from pathlib import Path
import sys,struct,json,lzma,collections,bisect,math,re
P=Path(__file__).resolve().parents[1]
root,maps,source=map(Path,sys.argv[1:])
sys.path[:0]=[str(P/'EXP183'),str(P/'EXP195'),str(P/'EXP203')]
from arrays import inputs
from parameters import TAIL
from feature_nodes import candidates,features_tag
W=collections.defaultdict(list)
for r in json.loads(lzma.decompress(source.read_bytes()))['rows']:
 if 'projectedMetres'in r:W[r['file'],r['stream']].append(r)
Z=collections.defaultdict(collections.Counter);G=collections.defaultdict(collections.Counter);summary=[]
for f in inputs(root,maps):
 for s in f['streams']:
  R=W.pop((f['sha'],s['id']),())
  if not R:continue
  b=s['data'];tag=features_tag(b)
  prefix=struct.pack('<H',tag)+b'\xff\xfe\xff'
  pattern=re.escape(prefix)+rb'([\x02-\x08])(?:D|t|h)\x00(?:[0-9]\x00)+'
  F=list(candidates(b,tag));C=[]
  for m in re.finditer(pattern,b):
   a,q=m.span()
   if (q-a-6)//2!=m[1][0]or b[q:q+7]!=bytes(7)or b[q+7]!=0x40 or b[q+8:q+12]!=b'\xff'*4:continue
   tail=TAIL if f['version']>=10000 else bytes(6)
   if b[q+12:q+12+len(tail)]!=tail:continue
   v=q+12+len(tail);sel=struct.unpack_from('<I',b,a-6)[0]
   C.append((a,v,b[a+6:q].decode('utf-16le'),sel))
  keys=[a for a,*_ in C]
  fkeys=[a for a,*_ in F]
  for r in R:
   p=r['at'];k=bisect.bisect_left(keys,p)-1;code=r['code'];U=Z[code]
   U['records']+=1
   if k<0 or p-C[k][1]>560:continue
   a,v,n,sel=C[k];dist=p-v;value=struct.unpack_from('<d',b,v)[0];meas=r['projectedMetres'];err=abs(value-meas);ftr=F[bisect.bisect_left(fkeys,a)-1]
   U['candidate']+=1
   U['precedingWordOne']+=sel==1
   U['matches']+=err<=1e-9
   U['lowercase']+=n[0]!='D'
   U['lowerMatches']+=n[0]!='D'and err<=1e-9
   U['controls']+=any(abs(struct.unpack_from('<d',b,v+delta)[0]-meas)<=1e-9 for delta in (-4,-2,2,4))
   G[code][dist,sel,err<=1e-9]+=1
   summary.append(dict(file=r['file'],stream=r['stream'],code=code,at=p,typedAt=v,name=n,precedingWord=sel,
                       value=value,projected=meas,error=err,formatNode=ftr[2],formatName=ftr[3]))
assert not W
print(json.dumps(dict(counts=Z,bands={k:[[list(j),v]for j,v in q.most_common()]for k,q in G.items()},rows=sorted(summary,key=lambda r:(r['file'],r['stream'],r['at']))),indent=1))
