from collections import Counter
from hashlib import sha256
import json
import lzma
from pathlib import Path
import sys

S=Path(sys.argv[1]).resolve()
D=Path(sys.argv[2]).resolve()
prior=lzma.decompress((S/'EXP2029/residual.ndjson.xz').read_bytes())
digest=sha256(prior).hexdigest()
assert digest==json.load(open(S/'EXP2029/counts.json'))['residualSHA256']=='3b8f751783dd29879692b12baa8a107c0582658dd61719f99b7c2ef1b64d2fbf'
ledger={}
for h,i,j,slots in map(json.loads,prior.splitlines()):
    key=(h,i,j)
    assert key not in ledger
    ledger[key]=slots
assert len(ledger)==289
proof=json.load(open(D/'proof.json'))
assert proof['counts']['extendedJointCandidates']==7
assert not proof['uncaptured']
verified={(tuple(q['key']),q['curve'],r[0]):(r,q)for q in proof['results']for r in q.get('rows',[])
          if r[3]=='savedUVDomainRefused' and r[5]==['root','literalRoot','strictXYZCell']}
assert len(verified)==7
controls=json.load(open(D/'controls.json'))
out={}
for t in controls:
    h,i,j=t['key']
    key=(h,i,j)
    row,q=verified.pop((key,t['curve'],t['row']))
    assert len(h)==64 and h.startswith('c292e7e2') and i==j==t['row']==0
    assert t['nativeFirstLimitEcho'] and t['solvedEndpoint'] and t['coarse']==[True,True]
    assert not t['projectionMatchesSavedXYZLiterally'] and not t['wrongSplineMatches'] and t['wrongSplineCount']==17
    assert [k for k,good in t['check'] if not good]==[-4,-2,2,4,'swap','otherSupport','originalLimit0','originalLimit1']
    assert q['axis']==1 and q['support'][0]==[5777,'PLANE'] and q['support'][1][1]=='B_SURFACE'
    assert row[4]==[[True,False,True],[True,True,True]]
    assert row[1]==t['at']
    a=t['at']
    for d,role in [(0,'U'),(8,'V')]:
        lo,hi=a+d,a+d+8
        [(x,y,k,ty)]=[(x,y,k,ty)for x,y,k,ty in ledger[key] if lo<y and x<hi]
        assert x<=lo<hi<=y and (k,ty)==('INTERSECTION_DATA.values','f')
        out.setdefault(key,[]).append([lo,hi,'localChart.splineExtendedDomain'+role+'WitnessBE64',2084,'plain'])
assert not verified
[(key,spans)]=out.items()
spans.sort()
assert len(spans)==14 and all(a[1]<=b[0]for a,b in zip(spans,spans[1:]))
assert sum(z-a for a,z,*_ in spans)==112
later=(2033,2034,2036,2038,2040,2042,2044,2051,2057,2068,2075,2076,2077,2083)
for q in later:
    x=S/f'EXP{q}'/'delta.json'
    data=x.read_bytes() if x.is_file() else lzma.decompress(x.with_suffix('.json.xz').read_bytes())
    for h,i,j,ranges in json.loads(data):
        assert j is None
        assert all(len(v)==5 for v in ranges)
print(json.dumps([[*key,spans]],separators=(',',':')))
