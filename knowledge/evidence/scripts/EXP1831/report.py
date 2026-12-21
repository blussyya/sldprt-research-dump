"""Separate the new ruling tests from the prior form-byte proof."""
import json
from collections import Counter
from pathlib import Path
import sys
root=Path(sys.argv[1])
report={}
for sample,path in zip(('original','net'),sys.argv[2:],strict=True):
    rows=json.load(open(path)); prior=json.load(open(root/f'EXP1809/{sample}.json'))
    t=Counter(); data=[]
    for row in rows:
        h,i,j,d,codes=row
        q=[]
        for c in codes:
            rules=c.pop('ruling')
            f=c['form'][1]; a=[v for v in rules if v['clamped']]
            t[f,'total']+=1
            t[f,'oneOrBothRulingAxes']+=bool(a)
            t[f,'periodicAxis']+=any(v['periodic'] for v in rules)
            t[f,'nonzeroTranslation']+=any(v.get('nonzeroTranslation') for v in a)
            t[f,'literalEqualWeightTranslation']+=any(v.get('nonzeroTranslation') and v['equalWeights'] for v in a)
            for v in a:t[f,'ruling.'+v['axis']]+=1
            q.append([c['nurbs'],f,rules])
        data.append([h,i,j,d,q])
    assert prior==rows
    report[sample]={'counts':[[*k,v] for k,v in sorted(t.items())], 'frames':data}
print(json.dumps(report,sort_keys=True,separators=(',',':')))
