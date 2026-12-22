from pathlib import Path
from base64 import b64decode
import json,sys
sys.path.insert(0,str(Path(sys.argv[1])/'EXP191'))
from manager import headers
for line in sys.stdin:
 r=json.loads(line)
 d={n.lower():b64decode(x) for _,n,x in r.pop('headers')}
 try:r['active']=[a[4] for a in headers(d['cmgrhdr2'],r['code'])[0] if a[3]]
 except Exception:r['active']=None
 r['exactHeaderMatches']=[int(k.split('-')[1]) for k,v in d.items() if k.endswith('-modelheader') and v==d.get('header2')]
 print(json.dumps(r,sort_keys=True,separators=(',',':')))
