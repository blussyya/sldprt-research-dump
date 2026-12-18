"""EXP-913. Join empty archive arrays to the independently checked native bodies."""
from pathlib import Path
import json

P=Path(__file__).resolve().parent
BASE=P.parent
checks=[]
for loc in ('original','sheet'):
    E=json.loads((P/f'checked-{loc}.json').read_text())
    N=json.loads((BASE/'EXP906'/f'checked-native-{loc}.json').read_text())
    for r in E:
        native,=[x for x in N if (x['file'],x['stream'])==(r['file'],r['stream'])]
        for q in r['empty']:
            nativeRow,=[x for x in native['labels'] if x['atom']==q['atom'] and x['owner']==q['modifier']]
            checks.append(dict(file=r['file'],stream=r['stream'],save=r['save'],
                               atom=q['atom'],owner=q['modifier'],nativeStates=nativeRow['matches']))
assert len(checks)==31 and sum(bool(r['nativeStates'])for r in checks)==30
print(json.dumps(checks,indent=2))
