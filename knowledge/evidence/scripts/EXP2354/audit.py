"""Check the proposed two-word assignments against the later profile-copy addition."""
import json
from pathlib import Path
import sys
S,D=map(Path,sys.argv[1:])
O=json.loads((D/'original.json').read_bytes())
P=json.loads((D/'proposal.json').read_bytes())
assert P==O['proposal'] and len(P)==12
prior=json.loads((S/'EXP2351/ledger.json').read_bytes())
assert prior['through']==2351
for h,i,a,z,*_ in P:
    assert z-a==4
    for k,j,part,rows in prior['extractedDelta']:
        if (h,i)==(k,j):
            assert part is None and not any(a<y and x<z for x,y,*_ in rows)
assert len({tuple(r[:4]) for r in P})==12
