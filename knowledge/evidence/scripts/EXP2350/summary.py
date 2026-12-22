from collections import Counter
from pathlib import Path
import json,sys
D=json.loads(Path(sys.argv[1]).read_bytes())
C=Counter()
for r in D:
    C['windows']+=1
    for k in ('states','ownPrimary'):C[k]+=r[k]
    for k in ('present','named','full','wider'):
        for j in range(2):C[k+'AtSlot'+str(j+1)]+=bool(r[k][j])
        C[k+'Both']+=all(r[k])
    C['coexistFull']+=bool(r['coexist'][2])
    C['sameChainWindows']+=bool(r['sameChain'])
    C['sameChainPairs']+=len(r['sameChain'])
    C['adjacentWindows']+=bool(r['adjacentMain'])
    C['adjacentPairs']+=len(r['adjacentMain'])
    C['forwardMainPairs']+=r['orderedMainReach'][0]
    C['reverseMainPairs']+=r['orderedMainReach'][1]
    C['forwardMainWindows']+=bool(r['orderedMainReach'][0])
    C['reverseMainWindows']+=bool(r['orderedMainReach'][1])
    C['bothDirections']+=all(r['orderedMainReach'])
    C['shiftWindows']+=any(any(a) for a in r['shifts'])
    C['sameChainShiftWindows']+=bool(r['sameChain']) and any(any(a) for a in r['shifts'])
    C['sameChainOtherKeyWindows']+=bool(r['sameChain']) and any(r['otherOwnerFit'])
    C['zeroDocumentSlot']+=r['zeroDoc']
print(json.dumps(dict(counts=C,sameChainFiles=len({r['h'] for r in D if r['sameChain']})),sort_keys=True,separators=(',',':')))
