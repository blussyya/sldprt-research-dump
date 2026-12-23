import sys,json,lzma,collections,functools,operator
from pathlib import Path
q=json.loads(lzma.decompress(Path(sys.argv[1]).read_bytes()))
counts=collections.Counter();defs=collections.Counter();shifts=collections.Counter();files=collections.defaultdict(set);frames=collections.defaultdict(set)
for r in q['frames']:
 counts.update(r['counts']);defs.update(r['definitions']);shifts.update({k:sum(v) for k,v in r['shifts'].items()})
 for k in r['counts']:files[k.split(':')[0]].add(r['h']);frames[k.split(':')[0]].add((r['h'],r['i'],r['j']))
out=collections.defaultdict(dict)
for k,n in sorted(counts.items()):out[k.split(':')[0]][k]=[n,defs[k],shifts[k]]
res={}
for name,v in out.items():
 masks=[int(k.split(':')[-1]) for k in v]; common=functools.reduce(operator.and_,masks)
 res[name]=dict(uses=sum(x[0] for x in v.values()),definitions=sum(x[1] for x in v.values()),shifted=sum(x[2] for x in v.values()),files=len(files[name]),frames=len(frames[name]),commonSlots=[i for i in range(24) if common&1<<i],rows=v)
print(json.dumps(dict(prior=q['prior'],frames=len(q['frames']),files=len(set(r['h'] for r in q['frames'])),counts=res),sort_keys=True,separators=(',',':')))
