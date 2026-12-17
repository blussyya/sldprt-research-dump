import collections,json,math,struct,sys
from pathlib import Path
P=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(P/'EXP183'))
from arrays import inputs
W=collections.defaultdict(list)
for r in json.load(open(sys.argv[3]))['rows']:
 m=r[10]
 if len(m)!=1 or m[0][0]=='current' or m[0][2] is None:continue
 W[r[0],r[1]].append(r)
K=collections.Counter();V=collections.defaultdict(collections.Counter);T={}
for f in inputs(Path(sys.argv[1]),Path(sys.argv[2])):
 d,c=f['sha'][:8],f['version']
 for s in f['streams']:
  i,b=s['id'],s['data']
  for r in W[d,i]:
   p=r[3];stage=r[10][0][1];body=r[10][0][2];owner=r[4];n=r[7]
   opts={'prefixWord1':p+36,'prefixWord2':p+40}
   if n==1:opts['onlyListValue']=p+46
   K['uniqueHistorical']+=1
   for name,o in opts.items():
    value=struct.unpack_from('<I',b,o)[0]
    V[name][value]+=1
    if value>3:K[name+'.nonSmall']+=1
    for field,x in [('stage',stage),('bodyPointer',body),('feature',owner)]:
     if value==x:
      K[name+'.equal.'+field]+=1
      if value>3:T.setdefault((name,field),set()).add(value)
      if value>=10:K[name+'.nonTrivial.'+field]+=1
print(json.dumps(dict(counts=K,frequent={n:o.most_common(20) for n,o in V.items()},distinct=[(list(k),sorted(x)) for k,x in T.items()]),indent=2))
