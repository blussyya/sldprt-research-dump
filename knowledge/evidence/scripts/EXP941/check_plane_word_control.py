"""EXP-941. Test whether the common Config-N value varies across other parts."""
import json
from collections import Counter,defaultdict
from pathlib import Path
import re
import struct
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP170'))
from names import inputs

C=b'moTransRefPlaneData_c'
TAG=struct.pack('<3H',65535,1,len(C))+C

seen=set()
by=defaultdict(Counter)
for f in inputs(*map(Path,sys.argv[1:])):
    if f['sha'] in seen:
        continue
    seen.add(f['sha'])
    for s in f['streams']:
        if s['type']!='Config-N':
            continue
        b=s['data']
        for m in re.finditer(re.escape(TAG),b):
            val,=struct.unpack_from('<I',b,m.end()+16)
            by[f['version']][val]+=1
total=sum(by.values(),Counter())
print(json.dumps(dict(parts=len(seen),records=total.total(),byValue=total,bySaveCode=by),sort_keys=True,indent=2))
