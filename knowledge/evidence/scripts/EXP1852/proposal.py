from hashlib import sha256
import json
from pathlib import Path
import sys

raw=Path(sys.argv[2]).read_bytes()
assert sha256(raw).hexdigest()=='a6a9b81d261660c23e96353646a796d2ac12bd418289f62abe6c3b943709e0eb'
ledger={}
for h,i,j,ranges in map(json.loads,raw.splitlines()):
    assert (h,i,j) not in ledger
    ledger[h,i,j]=ranges
assert len(ledger)==289 and sum(b-a for ranges in ledger.values() for a,b,_,_ in ranges)==134667
out={}
for row in json.load(open(sys.argv[1])):
    h,i,j,curve,chart,array,slot,number,a,b,xyz,stream_digest,frame_digest,prior,full=row
    matches=[r for r in ledger[h,i,j] if r[0]<b and a<r[1]]
    if prior:
        assert not matches
        continue
    assert full=='excluded' and len(matches)==1 and b==a+8
    lo,hi,declared,kind=matches[0]
    assert lo<=a<b<=hi and declared=='INTERSECTION_DATA.values' and kind=='f'
    out.setdefault((h,i,j),[]).append([a,b,'intersectionData.exactLiteralTranslatedBSurfaceChartVProjectionBE64',1852,'plain'])
assert sum(len(v) for v in out.values())==3
print(json.dumps([[*k,sorted(v)] for k,v in sorted(out.items())],separators=(',',':')))
