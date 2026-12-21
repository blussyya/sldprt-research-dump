import json,sys
from pathlib import Path
p=Path(sys.argv[1]);q=next(r for r in json.loads((p/'EXP2048/topology.json').read_text()) if r['h'].startswith('4df87793'))
assert q['cfg']==0 and q['save']==10000 and len(q['groups'])==1 and q['groups'][0]['body']==1
print(json.dumps(q))
