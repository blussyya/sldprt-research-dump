"""Combine disjoint literal plane-origin strata without double-counting common POINTs."""
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,sys

raw=Path(sys.argv[1]).read_bytes()
a=json.loads(raw); b=json.load(open(sys.argv[2])); assert len(a)==1214
z={r['h']:r for r in b}
assert len(b)==len(z)==sum(bool(r['count'].get('zero plane point withheld'))for r in a)
keys=['literal exact control','literal mismatch excludes','literal mismatch overlaps']
extras={'point owner reciprocal','point owner not reciprocal','zero plane normal withheld','zero plane origin admitted',*keys}
out=[]
for r in a:
    q=z.pop(r['h'],None)
    dead=r['count'].pop('zero plane point withheld',0)
    assert bool(dead)==bool(q)
    one=r.pop('digest')
    r['pointCountsByOrigin']=[r.pop('points'),0]
    r['witness']={'nonzeroOrigin':r['witness']}
    r['digestsByOrigin']={'nonzeroOrigin':one}
    if not q:
        out.append(r);continue
    assert all(r[k]==q[k]for k in ('h','group','config','code','solidBodies','ambiguousBodies'))
    accepted=sum(q['count'].get(k,0) for k in keys)
    assert accepted==q['count'].get('zero plane origin admitted',0)
    assert accepted+q['count'].get('zero plane normal withheld',0)==dead
    for k,v in q['count'].items():
        if k in extras:r['count'][k]=r['count'].get(k,0)+v
    r['distinct']=dict(Counter(r['distinct'])+Counter(q['distinct']))
    r['lowerDistancePowerBins']=dict(Counter(r['lowerDistancePowerBins'])+Counter(q['lowerDistancePowerBins']))
    r['planes']+=q['planes']
    r['pointCountsByOrigin'][1]=q['points']
    r['witness']['zeroOrigin']=q['witness']
    r['digestsByOrigin']['zeroOrigin']=q['digest']
    out.append(r)
assert not z
totals={}
for group in ('original','net'):
    rr=[v for v in out if v['group']==group]
    counts,distinct,bins=Counter(),Counter(),Counter()
    for v in rr:counts.update(v['count']);distinct.update(v['distinct']);bins.update(v['lowerDistancePowerBins'])
    extrema=sorted(map(int,bins))
    totals[group]={'files':len(rr),'admittedFiles':sum(bool(v['distinct'])for v in rr),
        'observations':counts,'pointPlanePairs':distinct,'distinctFramePlanes':sum(v['planes']for v in rr),
        'distinctFramePointsByOrigin':list(map(sum,zip(*(v['pointCountsByOrigin']for v in rr)))),
        'selectedSolidBodies':sum(v['solidBodies']for v in rr),'ambiguousBodies':sum(v['ambiguousBodies']for v in rr),
        'lowerBoundExponentExtrema':[extrema[0],extrema[-1]]if extrema else []}
print(json.dumps({'nonzeroOriginInputSHA256':sha256(raw).hexdigest(),'totals':totals,'perSource':out},sort_keys=True,separators=(',',':')))
