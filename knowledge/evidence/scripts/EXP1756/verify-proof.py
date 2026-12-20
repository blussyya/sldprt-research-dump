"""Check scope, exact endpoint refusals and degree-zero certificate results."""
from pathlib import Path
import json
import lzma
import sys

new,old=map(Path,sys.argv[1:3])
a=json.loads(new.read_bytes())
b=json.loads(lzma.decompress(old.read_bytes()))
fixed=set()
target=None
for f in a:
    for r in f['rows']:
        if 'point' not in r:
            continue
        q=r['point']['unroundedSplinePlane']
        ends=q.pop('isoEndpointComparisons')
        member=q.pop('isoFINMembership')
        if q['sign']:
            assert not ends and not member
            continue
        edge=r['ownership']['edge']
        assert edge in (5554,5848,6847) and edge not in fixed
        fixed.add(edge)
        assert len(ends)==2 and [x['domain'] for x in ends]==['native','commonTyped']
        for x in ends:
            assert x['everyEndpointOnPeerPlane'] and x['distinctEndpoints'] and x['commonOwnedPointGuard']
            assert x['FINPointMatchesLowHigh']==[[],[]] and x['LIMITPointMatchesLowHigh']==[[],[]]
            assert not x['directBothFIN'] and not x['reverseBothFIN']
        assert r['point']['peer']['FINSigns']=={5554:[0,1],5848:[0,0],6847:[0,-1]}[edge]
        if edge==5848:
            assert target is None
            target=member
            assert [x['FINSign'] for x in member]==['negative','positive']
            for point in member:
                assert len(point['domains'])==2
                for x,n,idx in zip(point['domains'],[3,2],[[3,6],[6]]):
                    assert x['knotAndBoundariesChecked']==n and not x['exactKnotOrdinalMatches']
                    assert not x['ownsPointAnywhere'] and x['exactOpenCommonRoots']==0
                    assert [c['span'] for c in x['cells']]==idx
                    assert all(c['commonPolynomialDegree']==0 and c['openCommonRoots']==0 for c in x['cells'])
        else:
            assert not member
assert fixed=={5554,5848,6847} and target is not None
assert a==b
print(json.dumps({'checkedTraceEnds':12,'edges':sorted(fixed),'membership':target},separators=(',',':')))
