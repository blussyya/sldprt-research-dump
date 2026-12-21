from collections import defaultdict,Counter
from pathlib import Path
import json,sys
p=json.loads(Path(sys.argv[1]).read_bytes())
counts=defaultdict(Counter);cert=[]
for r in p:
    C=counts[r['group']]
    C['rows']+=1
    C[r['status']]+=1
    if r['status']!='selected source checked':
        continue
    C['current one-word matches']+=bool(r['hits'])
    C['prior match now absent']+=r['priorOnly']
    if not r['hits']:
        continue
    C['current exact single owner']+=len(r['hits'])==1
    C['right matches']+=bool(r['right'])
    C['wider left matches']+=bool(r['wider'])
    C['displaced matches']+=any(r['shift'])
    C['competing left name words']+=bool(r['competitors'])
    C['same preceding and following stamp']+=r['sameKey']
    C['no local document']+=not r['localDocument']
    if len(r['hits'])!=1 or r['refused'] or not r['following'] or r['sameKey'] or r['right'] or r['wider'] or any(r['shift']):
        continue
    C['anchored exact candidate without tested phase/range rival']+=1
    C['also no competing left word']+=not r['competitors']
    if not r['competitors']:
        cert.append([r['group'],r['h'],r['i'],r['cfg'],r['c'],r['a'],r['z'],r['hits'][0],r['localDocument']])
print(json.dumps(dict(counts=counts,scoped=sorted(cert)),sort_keys=True,separators=(',',':')))
