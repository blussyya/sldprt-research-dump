from collections import Counter,defaultdict
from pathlib import Path
import json,sys
rows=json.loads(Path(sys.argv[1]).read_bytes())
C=defaultdict(Counter); samples=defaultdict(list)
for r in rows:
    h=r['h'][:8]; cats=[C[h],C['all']]
    own=r['ownHead']; active=r['active']; history=r['ownHistory'] or {}
    sib=[s[2] for s in r['siblings']]
    for c in cats:
        c['rows']+=1
        c['own config is selected']+=r['cfg']==r['selected']
        c['own primary exact']+=own['count']>0
        c['selected primary exact']+=active['count']>0
        c['own history exact']+=bool(history.get('hits'))
        c['own history checked']+=r['ownHistoryStatus']=='checked'
        c['any sibling exact']+=any(x['count'] for x in sib)
        c['both siblings exact']+=all(x['count'] for x in sib)
        c['exact on any displaced read']+=any(any(x['shift'])for x in [own,active,*sib]) or bool(history.get('shifts'))
        c['any wider same-type prefix']+=any(x['widerEqualPrefix'] for x in [own,active,*sib])
        c['active unique']+=active['count']==1
    if any(any(x['shift'])for x in [own,active,*sib]) or history.get('shifts'):
        continue
    if any(x['widerEqualPrefix'] for x in [own,active,*sib]):
        continue
    pattern=None
    if not own['count'] and history.get('hits') and not active['count'] and not any(x['count'] for x in sib):
        pattern='only own history of compared sources'
    if active['count']==1 and not any(x['count'] for x in sib):
        pattern='unique selected face with no exact sibling'
    if pattern:
        for c in cats:c[pattern]+=1
        samples[pattern].append([r['h'],r['i'],r['a'],r['cfg'],r['c'],r['t'],r['selected'],
                                 own['count'],active['hit'],history.get('first'),[x[0]for x in r['siblings']]])
print(json.dumps(dict(counts=C,samples={k:sorted(v)[:4] for k,v in samples.items()}),separators=(',',':'),sort_keys=True))
