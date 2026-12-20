"""Retain only exact same-scope newly created face-radius witnesses."""
from collections import Counter
import json
from pathlib import Path
import sys

out={}
spans=[]
for group,scope_arg,native_arg in [('Original',sys.argv[1],sys.argv[2]),('Net',sys.argv[3],sys.argv[4])]:
    scope=json.loads(Path(scope_arg).read_text())
    native=json.loads(Path(native_arg).read_text())
    refs={(r['h'],r['i'],r['at']):r for r in scope['rows']}
    counts=Counter()
    codes=Counter()
    accepted=[]
    refusals=[]
    for r in native:
        k=(r['h'],r['i'],r['at'])
        q=refs.pop(k)
        exact,following,left=r['test']
        assert r['a']==q['a'] and r['z']==q['z'] and r['at']==r['z']-10
        assert r['a']<=r['at']<r['at']+8<=r['z']
        counts['candidates']+=1
        assert sum(x[-1] for x in q['rightChecks'])==1
        for d,inside,pre,hit in q['rightChecks']:
            counts['rightValidPlus'+str(d)]+=hit
            counts['rightPrefixFailedPlus'+str(d)]+=inside and not pre
            counts['rightComponentMismatchPlus'+str(d)]+=pre and not hit
        counts['leftNameReadable']+=left['id']>=0
        counts['followingNameReadable']+=following['id']>=0
        counts['followingMatches']+=bool(following['matches'])
        counts['leftNameMatches']+=bool(left['matches'])
        counts['nativeStatesAvailable']+=r['nativeStates']>0
        counts['freshFaceAvailable']+=exact['available']>0
        counts['ownShiftMatches']+=sum(exact['shifts'])
        counts['ownMicronMatches']+=exact['micron']
        if not exact['matches'] or any(exact['shifts']) or exact['micron'] or following['matches'] or left['matches']:
            refusals.append([r['h'],r['i'],r['cfg'],r['c'],r['at'],r['nativeStates'],exact['available']])
            continue
        m=sorted(exact['matches'],key=lambda x:(x[0],x[1],x[4],x[5] or -1,x[6] or -1))
        assert not any(x[-1] for x in m)
        atoms=sorted({x[0] for x in m})
        kinds=sorted({x[3] for x in m})
        counts['exact']+=1
        codes[r['c']]+=1
        accepted.append([r['h'],r['i'],r['cfg'],r['c'],r['at'],exact['id'],atoms,kinds,len(m),m[0],q['rightChecks']])
        if group=='Original':
            spans.append([r['h'][:8],r['i'],r['at'],r['at']+8,'componentTail.checkedCreatedFaceRadiusMetresLE64'])
    assert not refs
    counts['partsWithExactMatch']=len({r[0] for r in accepted})
    counts['acceptedSaveCodes']=len(codes)
    out[group]=dict(counts=counts,bySaveCode=codes,accepted=accepted,refused=refusals,
                    rightRefusals=scope.get('rightRefusals',[]))
assert len({tuple(r[:4]) for r in spans})==len(spans)
print(json.dumps(dict(groups=out,proposed=sorted(spans)),sort_keys=True,separators=(',',':')))
