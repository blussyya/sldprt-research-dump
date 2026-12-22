import json,sys
from pathlib import Path
O=json.loads(Path(sys.argv[1]).read_bytes())
assert O['counts']==dict(alreadyMapped=0,endShiftHits=0,matched=61,pastRelease=0,shiftHits=0)
D=[]
for q in O['rows']:
    h,i,x,a,z=q['h'],q['i'],q['x'],q['start'],q['end']
    assert len(h)==64 and 0<a<=x<x+4<=z and q['c']==q['release']==7000
    D.append([h,i,x,x+4,'referenceDisplayLegacyBlock.savedReleaseLE32','outside',a,z,
              'referenceDisplay.emptyCString','parameterLeadIn.prefixWordsUnknown',q['streamSHA256']])
assert len({tuple(r[:4]) for r in D})==len(D)==61
print(json.dumps(D,separators=(',',':')))
