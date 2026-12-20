"""Pass only verified multi-native Features IDs to the native replay."""
import json
from pathlib import Path
import sys

rows = []
for name in sys.argv[1:]:
    for r in json.loads(Path(name).read_text())['rows']:
        if len(r['ids'])>1 and r['status']=='agrees':
            rows.append(dict(group=r['group'],h=r['h'],ids=r['ids'],
                             sel=r['selected'],features=[r['xml']]))
print(json.dumps(dict(rows=sorted(rows,key=lambda r:r['h'])),sort_keys=True,separators=(',',':')))
