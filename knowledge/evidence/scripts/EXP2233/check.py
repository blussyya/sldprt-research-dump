from collections import Counter,defaultdict
from pathlib import Path
import lzma,json,sys
S=Path(sys.argv[1]);old=json.load(lzma.open(S/'EXP1945/merged.json.xz'))
P={r['h']:r for r in old['perSource'] if r['code']==18000 and r['group']=='original'}
paths=[json.load(open(p))for p in sys.argv[2:]]
out=[];T=defaultdict(Counter);TS=defaultdict(Counter)
for a,b in zip(*paths,strict=True):
    p=P[a['h']]
    assert a['h']==b['h'] and a['config']==b['config']==p['config']
    assert a['expandedDigest']==b['expandedDigest']
    assert a['digest']==p['digestsByOrigin']['nonzeroOrigin'] and b['digest']==p['digestsByOrigin'].get('zeroOrigin','e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855')
    counts=Counter(a['count'])+Counter(b['count'])
    for k in ('literal mismatch excludes','literal mismatch overlaps','literal exact control'):
        assert counts[k]==p['count'].get(k,0)
    scopes={}
    for k in a['precision']:
        q=Counter(a['precision'][k])+Counter(b['precision'][k])
        r=Counter(a['precisionStrict'][k])+Counter(b['precisionStrict'][k])
        assert sum(q.values())==counts['literal mismatch excludes']+counts['literal mismatch overlaps']
        assert sum(r.values())==counts['literal mismatch excludes']
        T[k].update(q);TS[k].update(r)
        scopes[k]=[q,r]
    out.append(dict(h=a['h'],config=a['config'],expandedDigest=a['expandedDigest'],counts=counts,
                    comparisons=scopes))
assert len(out)==16 and sum(bool(sum(r['comparisons']['BODY'][0].values()))for r in out)==13
print(json.dumps(dict(rows=out,all=T,strictCellExcluded=TS),sort_keys=True,separators=(',',':')))
