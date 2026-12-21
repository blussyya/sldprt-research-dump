from hashlib import sha256
import json
from pathlib import Path
import sys
S=Path(sys.argv[1]); D=Path(sys.argv[2])
p=json.load(open(D/'proof.json'))
old=json.load(open(S/'EXP1682/proof.json'))
h,i,j,a,z=(*[p[k]for k in ('h','stream','frame')],*p['span'])
assert h.startswith('300f9732') and len(h)==64 and (i,j,a,z)==(13,0,3140,3152)
[r]=[r for r in old['streams'] if (r['h'],r['i'],r['j'])==(h,i,j)]
assert any(u<=a<z<=v for u,v,*_ in r['gaps'])
assert all(v<=a or z<=u for h0,i0,j0,u,v,*_ in old['proposed']if (h0,i0,j0)==(h,i,j))
assert p['baseExpandedOutside']==683 and p['baseVisualStatesOutside']==379 and p['newBytes']==z-a==12
assert all(c['unshifted'] and not c['shiftedAccepted'] and c['orderedDistinctCount']==10 and not c['matchedConcurrentState']
           for c in p['checkedWitnesses'])
print(json.dumps([[h[:8],i,j,[[a,z,'visualBodyList.checkedHistoricalHeadAtomCopiesLE32',2110,'outside']]]],separators=(',',':')))
