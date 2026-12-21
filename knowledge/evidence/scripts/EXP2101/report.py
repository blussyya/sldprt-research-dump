"""Keep byte extent and typed support order separate from UV meanings."""
import collections
import json
import sys

data=json.load(sys.stdin)
assert len(data)==289
C=collections.Counter()
seen=collections.defaultdict(set)
scope=[]
for r in data:
    groups=r['remaining']
    if not groups:continue
    h=r['h']; i=r['stream']; j=r['frame']
    out=[]
    for a in groups:
        assert 'reason' not in a
        n=a['end']-a['begin']
        assert n>0 and n%8==0
        order=tuple(a['family']); assert len(order)==2
        k=(a['uv'],*order); C[k]+=n
        seen[k].add((h,i,j,a['curve']))
        out.append([a['begin'],a['end'],a['uv'],order,a['curve'],a['companion'],a['chart'],a['chartRows']])
    scope.append([h,i,j,r['expandedDigest'],sorted(out)])
assert sum(C.values())==70816
assert [*C.most_common(4)]==[((4,'B_SURFACE','CYLINDER'),31328),((4,'PLANE','B_SURFACE'),12376),
                            ((4,'CYLINDER','CYLINDER'),5968),((4,'PLANE','CONE'),4872)]
print(json.dumps({'framesRead':289,'remainingBytes':sum(C.values()),
                  'families':[[*k,n,len(seen[k])] for k,n in sorted(C.items(),key=lambda x:(-x[1],x[0]))],
                  'scope':scope},sort_keys=True,separators=(',',':')))
