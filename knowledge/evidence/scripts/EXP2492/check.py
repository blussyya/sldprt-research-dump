from collections import Counter
from hashlib import sha256
import json
import sys

g=json.load(sys.stdin)
assert len(g)==1178 and len({r['h'] for r in g})==1178
g.sort(key=lambda r:r['h'])
stats={}
for mode,n in [('original',179),('net',999)]:
    grp=[r for r in g if r['group']==mode]
    assert len(grp)==n
    cs=Counter()
    saves=Counter()
    for r in grp:
        cs['filesWithDirectBCurve']+=bool(r['result'] or r['loose'])
        cs['looseDirectUses']+=len(r['loose'])
        for a in r['result']:
            cs['physicalNurbs']+=1
            cs['directEdgeUses']+=len(a['links'])
            saves[r['code']]+=1
            cs[a['state']]+=1
            if a['state']!='checked typed 3D counted prefix':continue
            p,w,c,k,periodic,rational=a['values']
            cs['rational']+=rational
            cs['periodic']+=periodic
            cs['rationalNonPositiveWeights']+=a['rationalPositiveWeights'] is False
            cs['curvesWithTail']+=bool(a['tailKinds'])
            cs['physicalTailPairs']+=len(a['tailKinds'])
            cs['physicalTailLiteralNull']+=sum(s=='literal null' for s,_ in a['tailKinds'])
            cs['physicalTailNumericZero']+=sum(s=='zero' for s,_ in a['tailKinds'])
            cs['shiftedCountMatches']+=sum(a['shiftedMatches'])
            cs[f'degree{p}']+=1
    stats[mode]=dict(counts=cs,saveCodes=saves)
proof=[r for r in g if r['result'] or r['loose']]
out=dict(cohorts=stats,fullScopeIdentity=sha256(repr([(r['h'],r['stream'],r['expandedDigest'])for r in g]).encode()).hexdigest(),rows=proof)
print(json.dumps(out,separators=(',',':'),sort_keys=True))
