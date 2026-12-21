from collections import Counter
from hashlib import sha256
from pathlib import Path
import json,lzma,subprocess,sys

o,p=map(Path,sys.argv[1:3])
r=p/'EXP1733'
base=p/'EXP1688/proof.json.xz'
raw=subprocess.check_output([sys.executable,'-B',r/'propose.py',r/'original-proof.json.xz',base])
assert sha256(raw).hexdigest()==(r/'delta.sha256').read_text().strip()
previous={(h,i,j):{(a,b) for a,b,*_ in rows} for h,i,j,rows in json.loads(raw)}
proof=json.load(lzma.open(r/'original-proof.json.xz'))
prior={(f['h'],f['stream'],f['frame'],f['expandedDigest']):{
     (row['surface'],row['data'],p[0]):p for row in f['records'] for p in row['parts']} for f in proof}
count=Counter()
labels=Counter()
shifts=Counter()
seen=set()
results=[]
for h,i,j,digest,rows in json.loads(o.read_bytes()):
    exact=previous.get((h[:8],i,j),set())
    frozen=prior[h,i,j,digest]
    cases=[]
    for v in rows:
        for key,a,b,own,other,reverse,relative,control,p1,p2 in v['slots']:
            ident=v['surface'],v['data'],key
            assert b-a==16 and a>=0
            assert not reverse
            shifts['trials']+=sum(x is not None for x in control)
            shifts['matches']+=sum(x==1 for x in control)
            if p1 or p2:
                assert ident not in frozen and (a,b) not in exact
                cohort='U-periodic surface'
            else:
                old=frozen[ident]
                assert [a,b,own,other,reverse,relative]==[old[1],old[2],old[4],old[5],old[6],old[12]]
                cohort='axis tie' if own and other else 'own-axis mismatch'
            if (a,b) in exact:
                assert own and not other and not (p1 or p2)
                count['EXP1733 exact axis']+=1
                seen.add((h[:8],i,j,a,b))
                continue
            assert all(b<=x or y<=a for x,y in exact)
            count[cohort]+=1
            labels[(key,cohort)]+=1
            cases.append([a,b,'localSurfaceData.'+key+'.storedOrderedIntervalBE64Pair',1821,'plain'])
    cases.sort()
    assert all(a[1]<=b[0] for a,b in zip(cases,cases[1:]))
    if cases:results.append([h,i,j,cases])
assert len(seen)==sum(map(len,previous.values()))==2711
assert count=={'EXP1733 exact axis':2711,'axis tie':528,'own-axis mismatch':129,'U-periodic surface':4}
residual=json.loads((p/'EXP1779/residual-proof.json').read_text())['remainingByDeclaredField']
fields=Counter()
for (key,_),n in labels.items():
    fields['SURFACE_DATA.'+key+'|i']+=16*n
assert all(residual[k]==v for k,v in fields.items())
report=dict(counts=dict(count),roles={'|'.join(k):v for k,v in sorted(labels.items())},controls=dict(shifts),matchedEXP1779BytesByField=dict(fields),
            oldDeltaSHA256=sha256(raw).hexdigest(),deltaBytes=sum(b-a for f in results for a,b,*_ in f[-1]))
print(json.dumps(report,separators=(',',':')),file=sys.stderr)
print(json.dumps(results,separators=(',',':')))
