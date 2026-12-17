from pathlib import Path
from collections import Counter
import gzip,json,sys
for source in sys.argv[1:]:
 root=Path(source)
 stats=Counter()
 byFork=Counter()
 rows=[]
 hist=Counter()
 for p in sorted(root.glob('*.json.gz')):
  q=json.loads(gzip.decompress(p.read_bytes())); stats['files']+=1
  stats[q['container']]+=1
  for s in q['streams']:
   if 'tail' in s:
    field=int.from_bytes(bytes.fromhex(s['tail'])[:4],'little')
    hist[field]+=1
   if s['type']=='History' and 'tail' not in s:hist['noTail']+=1
   for d in s['parts']:
    if d['kind']!='deltas':continue
    stats['deltaStreams']+=1
    stats['stages']+=len(d['stages'])
    stats['visited']+=d.get('visited',0)
    stats['bytes']+=d['n']
    stats['covered']+=d.get('covered',0)
    k=d.get('maxForkDepth',0)
    byFork[k]+=1
    stats['error']+=bool(d.get('error'))
    stats['mismatchCases']+=bool(d.get('mismatch'))
    if k>1:
     rows.append([q['sha'],q['version'],s['id'],d['n'],k,len(d['stages']),d.get('mismatch')])
 print(json.dumps(dict(stats=stats,depth=byFork,deep=rows,history={str(k):v for k,v in hist.items()}),sort_keys=True))
