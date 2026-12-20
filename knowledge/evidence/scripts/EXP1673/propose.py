"""Keep only complete copied atom words with an exact own-config face name."""
from collections import Counter
import json
import sys
P=json.load(open(sys.argv[1]))
N=json.load(open(sys.argv[2]))
atlas=next(x for x in json.load(open(sys.argv[3]))
           if (x['k'],x['pre'],x['post'])==('Config-N-ResolvedFeatures','checkedCopiedName.nativeWord7','topologyComponent.innerTag'))
gaps={(h,i,a,z) for h,i,c,a,z in atlas['rows']}
counts=Counter(gaps=atlas['count'],outside=atlas['bytes'])
ranges=[]
for r in P:
    h,i,a,z=(r[x] for x in ('h','i','a','z'))
    assert (h,i,a,z) in gaps
    if r['code']!=9000:
        assert not any(x['same'] or x['sibling'] for x in r['checks'])
        counts['otherCodeCandidates']+=1
        continue
    assert z-a==126
    x,y,q=r['checks']
    assert r['name'] is not None and r['name'][2]==83
    for n,o in ((x,23),(y,27)):
        assert n['at']==a+o and n['bodyAtomMatchesRight'] and n['otherAtomMatches']
        assert all(hit[0]=='body' for hit in n['same']+n['sibling'])
        assert n['same']==x['same'] and n['sibling']==x['sibling']
    assert x['shifts']==[0,0,0,len(x['same'])] and y['shifts']==[len(y['same']),0,0,0]
    assert not q['same'] and not q['sibling'] and not any(q['shifts'])
    own=[v for v in x['same'] if v[-2]]
    sib=[v for v in x['sibling'] if v[-2]]
    counts['twoCopies']+=1
    counts['hasExactSibling']+=bool(sib)
    counts['siblingOnly']+=bool(sib) and not own
    counts['own']+=bool(own)
    counts['ownHead']+=any(v[1] is None for v in own)
    counts['ownPrior']+=any(v[1] is not None for v in own)
    if own:
        for n in [x,y]:
            ranges.append([h,i,n['at'],n['at']+4,'topologyBackup.checkedBodyAtomCopyLE32'])
assert len({tuple(x) for x in ranges})==len(ranges)
assert sum(z-a for _,_,a,z,_ in ranges)==40 and not N['rows']
print(json.dumps(dict(counts=counts,net=N['counts'],proposed=sorted(ranges)),sort_keys=True,separators=(',',':')))
