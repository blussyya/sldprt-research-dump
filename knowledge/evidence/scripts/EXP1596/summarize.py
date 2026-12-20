"""Count the wire words and check the exact storage results."""
from collections import Counter, defaultdict
import json
import sys

C=defaultdict(Counter)
parts=Counter()
streams=Counter()
T=Counter()
for r in json.load(sys.stdin):
    parts[r['group']]+=1
    for s in r['sections']:
        streams[r['group'],s['role'],s.get('ordered','refused')]+=1
        for k,d in s.get('types',{}).items():
            assert d['words']==d['hexMatch']==d['parsedMatch']
            assert d['words']==d['finite']+d['sentinel']+d['nonfinite']
            assert d['decimalTaggedMatch']==d['finite']
            assert d['negativeZero']==d['plainJSONLoss']
            C[r['group']].update(d)
            T[k]+=d['plainJSONLoss']
print(json.dumps(dict(groups=C,parts=parts,sections=[[*k,v]for k,v in sorted(streams.items())],
    signedZeroLossByType=T),sort_keys=True,indent=2))
