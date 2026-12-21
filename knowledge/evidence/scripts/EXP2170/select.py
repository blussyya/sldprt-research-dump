import json,lzma,sys
from pathlib import Path
s=Path(sys.argv[1]); group=sys.argv[2]
d=json.load(lzma.open(s/'EXP1448/checked.json.xz'))
rows=[[r['h'],r['code'],r['sel']['selected'],r['sel']['ids']]
      for r in d['rows'] if r['group']==group and r['sel'] and len(r['sel']['ids'])>1]
print(json.dumps(dict(rows=sorted(rows)),sort_keys=True,separators=(',',':')))
