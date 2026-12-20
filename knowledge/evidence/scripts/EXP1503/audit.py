from pathlib import Path
import json
import sys

root = Path(sys.argv[1])


def read(label):
    return list(map(json.loads, (root / (label + '.ndjson')).read_text().splitlines()))


rows = [r for e in (373,468,378,1524,10898) for r in read(f'edge{e}')]
good = [r for r in rows if r['status']=='whole root chain']
bad = [r for r in rows if r not in good]
assert len(rows)==8 and len(good)==6 and len(bad)==2
assert all(r['edge']==378 and r['acceptedBeforeRefusal']==29 and r['attemptsWithOppositeBoundarySigns']==0 for r in bad)
assert all(r['boxes']==64 and r['joins']==63 for r in good)
assert max(max(r['endpointUpperZeptometres']) for r in good)==1164861
assert sum(r['heldInOpenCells'] for r in good)==10
assert max(r['heldPointUpperZeptometres'] for r in good)==535333
assert all(r['storedTolerances']=={'edgeTolerance':None,'vertexTolerances':[None,None],
                                  'bodyResolution':'3a8c30e28e79453e'} for r in rows)
assert read('edge373')==read('edge373-repeat65')
control=read('edge373-opposite')
assert all(r['status']=='whole root chain' and min(r['endpointUpperZeptometres'])>4*10**18 for r in control)
print('Six complete local root chains, ten chart witnesses, two refusals, and two displaced opposite-offset controls.')
