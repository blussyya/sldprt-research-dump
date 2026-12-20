"""Compare the bin test to the earlier raw LINE refusal roster."""
import collections
from fractions import Fraction as F
import json
import lzma
import sys
p,b=(json.load(lzma.open(x,'rt')) for x in sys.argv[1:])
assert all(p[k]==b[k]for k in ('h','face','surface','config'))
old={(l['loop'],r['edge'])for l in p['loops']for r in l['rows']if 'vertex misses literal line' in r['refusals']}
total=collections.Counter()
byLoop=collections.defaultdict(collections.Counter)
seen=set();low=[]
for r in b['rows']:
    key=(r['loop'],r['edge'])
    assert key in old and key not in seen
    seen.add(key)
    s=r['status'];total[s]+=1;byLoop[r['loop']][s]+=1
    if s=='inside-bin fixed-direction witness':
        assert r['fixedLiteralDirection'] and r['exactOriginalPlane'] and r['orientationAgrees']
        assert len(r['witnessDigest'])==64 and not r['exclusions']
    elif s=='rounding bins incompatible':
        assert any(z['pair']=='first to second' and F(*z['minMax'][0])*F(*z['minMax'][1])>0 for z in r['exclusions'])
        a=F(*r['endToEndTransverseLowerSquared'])
        k=r['endToEndTransverseLowerZm']
        assert a>0 and k*k<=a*10**42<(k+1)*(k+1)
        low.append(k)
assert len(old)==len(seen)==103
assert total=={'inside-bin fixed-direction witness':8,'rounding bins incompatible':95}
assert byLoop[20198]['rounding bins incompatible']==6 and byLoop[11254]['rounding bins incompatible']==8
print(json.dumps({'total':total,'byLoop':byLoop,'minimumPerEdgeTransverseLowerBoundZm':min(low),
                  'maximumPerEdgeTransverseLowerBoundZm':max(low)},sort_keys=True,indent=1))
