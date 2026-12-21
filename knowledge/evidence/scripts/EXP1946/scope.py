from collections import defaultdict
from hashlib import file_digest
import json,lzma,sys
from pathlib import Path
s,mode,p=Path(sys.argv[1]),sys.argv[2],Path(sys.argv[3])
def load(f):return json.load(lzma.open(f,'rt'))
if mode=='original':
    with p.open('rb') as f:
        assert file_digest(f,'sha256').hexdigest()=='e7f840aa0f878beecce8cdd2683be6257da8bd645356f44218d6683227834e21'
    rows=[(h,c,i,a,z) for h,i,c,a,z,l,r,n in json.load(p.open())['rows'] if (l,r)==('referenceDisplay.emptyCString','parameterLeadIn.prefixWordsUnknown')]
    assert len(rows)==65 and sum(z-a for h,c,i,a,z in rows)==35675
print(json.dumps(dict(rows=rows),separators=(',',':')))
