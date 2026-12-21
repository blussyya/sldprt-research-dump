"""Pin the old gap group and choose separate comparison widths from EXP1702."""
from hashlib import sha256
from pathlib import Path
import json,sys

a=Path(sys.argv[1]).read_bytes()
assert sha256(a).hexdigest()=='e7f840aa0f878beecce8cdd2683be6257da8bd645356f44218d6683227834e21'
all0=[(h,c,i,a,z) for h,i,c,a,z,l,r,n in json.loads(a)['rows'] if (l,r)==('copiedNamingLink.savedSecond','feature.name')]
assert len(all0)==207 and sum(z-a for _,_,_,a,z in all0)==41491 and len({h for h,*_ in all0})==54
widths=(111,107,504,608,332,122,126,134,130,166)
print(json.dumps(dict(rows=[q for q in all0 if q[4]-q[3] in widths]),separators=(',',':')))
