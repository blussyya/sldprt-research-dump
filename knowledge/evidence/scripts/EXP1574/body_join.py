"""Join guarded body runs to already typed release offsets and native atoms."""
from collections import defaultdict
import json
import lzma
from pathlib import Path
import sys

S=Path(sys.argv[1])
P=Path(sys.argv[2])
output=[]
proposed=[]
for cohort,stem in (('original','rf-word-release'),('net','rf-word-release-net')):
    G=json.load(open(P/(stem+'-layout.json')))['rows']
    N={(r['h'],r['i'],r['start']):r for r in json.load(open(P/(stem+'-native.json')))}
    R=defaultdict(list)
    for row in json.load(lzma.open(S/'EXP1220'/f'{cohort}-release-prefixes.json.xz'))['rows']:
        R[row['file'],row['stream']].append(row)
    for q in G:
        r=N[q['h'],q['i'],q['start']]
        c=[x for x in R[q['h'][:8],q['i']] if x['code']==q['c'] and x['a']==q['end']+79]
        assert len(c)<=1
        exact=c[0]['a'] if c else None
        s=r['states']
        assert not any(x['shifted'] for x in s)
        current=[g['index'] for g in s if g['keys'] and g['stage'] is None]
        earlier=[[g['index'],g['stage']]for g in s if g['keys'] and g['stage'] is not None]
        scoped=[[g['index'],g['stage']] for g in s if any(i[-1]for i in g['identified'])]
        output.append(dict(cohort=cohort,h=q['h'],cfg=q['cfg'],stream=q['i'],at=q['start'],
                           key=q['key'],count=q['count'],release=exact,current=current,earlier=earlier,
                           adjacentNamedFace=scoped,nativeChecks=len(s)))
        if cohort=='original' and exact and scoped:
            assert q['left']<=q['countAt']<q['start'] and q['end']<=q['stop'] and q['stop']==exact
            proposed.append([q['h'],q['i'],q['countAt'],q['start'],'bodyReleaseRun.componentCount'])
            for j in range(q['count']):
                a=q['start']+q['width']*j+11
                proposed.append([q['h'],q['i'],a,a+4,'bodyReleaseRun.sameScopeNativeAtomCopy'])
print(json.dumps(dict(rows=output,proposed=proposed),sort_keys=True,separators=(',',':')))
