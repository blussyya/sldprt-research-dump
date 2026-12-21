"""Reproduce older SP-based trim directions while testing child-only controls."""
from collections import Counter
import json,lzma,sys

mode=sys.argv[1]
v=json.load(sys.stdin)
frames=v['frames'] if mode=='original' else v
out=[]; totals=Counter()
def polarity(x):
    assert x in (43,45)
    return 1 if x==43 else -1
for q in frames:
    rows,order=q['associations'],q['orders']
    if not rows:
        assert not order
        continue
    totals.update(q['counts'])
    totals.update('octet'+str(x[2]) for x in rows)
    for row in order:
        wrap,sp,n=row[4],row[5],row[7]
        child=row[9]
        totals['order'+str(n)]+=1
        totals['wrapperOnlyAgrees']+=n==polarity(wrap)
        totals['basisOnlyAgrees']+=n==polarity(sp)
        totals['productAgrees']+=n==polarity(wrap)*polarity(sp)
        if child:
            c=polarity(child[1])
            totals['childOnlyAgrees']+=n==c
            totals['childDisagreesViaBasis']+=n!=c and n==polarity(sp)
        else:
            totals['childUnavailable']+=1
    out.append([q['h'],q['stream'],q['frame'],q['streamDigest'],q['expandedDigest'],rows,order])
if mode=='original':
    assert len(frames)==289 and totals['spCurves']==2462
    prior=json.load(lzma.open(sys.argv[2]))
    for my,theirs in (('order1','parameterOrder.SP_CURVE.1'),('order-1','parameterOrder.SP_CURVE.-1'),
                       ('wrapperOnlyAgrees','wrapperOnlyAgrees.SP_CURVE'),('basisOnlyAgrees','basisOnlyAgrees.SP_CURVE'),
                       ('productAgrees','productAgrees.SP_CURVE')):
        assert totals[my]==prior['counts'][theirs]
    first={(q['h'],q['stream'],q['frame']):(q['streamDigest'],q['expandedDigest']) for q in prior['frames']}
    assert all(first[h,s,i]==(sd,ed) for h,s,i,sd,ed,*_ in out)
assert totals['spCurves']==totals['octet43']+totals['octet45']
assert not totals['shiftedCompound']
print(json.dumps(dict(summary=totals,frames=out),sort_keys=True,separators=(',',':')))
