"""Map only full unshifted words with a single native name type."""
from collections import Counter
import json
from pathlib import Path
import sys

D=Path(sys.argv[1])
counts={}
parts={}
out=[]
types={40:2,47:2,72:1,74:1,77:1,81:3,83:3}
for mode,suffix in (('original',''),('net','-net')):
    L=json.loads((D/('config-property-name'+suffix+'-layout.json')).read_text())['rows']
    W={(r['h'],r['i'],r['a']):r for r in L}
    C=counts.setdefault(mode,Counter())
    P=set()
    for q in json.loads((D/('config-property-name'+suffix+'-native.json')).read_text()):
        r=W.pop((q['h'],q['i'],q['a']))
        C['tested']+=1
        if not q['ownStates']:continue
        C['readableScope']+=1
        C['readableWithHistoryRejection']+=bool(q['ownRejected'])
        if not q['ownOwnerPresent']:continue
        C['exactOwnerStamp']+=1
        v=next((x['tests']for x in q['compared'] if x['cfg']==q['cfg']),[[]]*5)
        if not v[2]:continue
        C['unshifted']+=1
        if any(v[j]for j in (0,1,3,4)):
            C['shiftedAlternative']+=1
            continue
        ts={p['ref'][0]for p in v[2]}
        if len(ts)!=1:
            C['multipleTypes']+=1
            continue
        t,=ts
        n=types[t]
        a,z=q['a'],q['z']
        assert a+4*n<=z
        P.add(q['h'])
        C['accepted']+=1
        C['bytes']+=4*n
        C['oneBodyFace']+=len(v[2])==1
        C['headWitness']+=any(x['head']for x in v[2])
        C['acceptedWithSiblingNative']+=bool(q['otherStates'])
        C['siblingTie']+=any(x['tests'][2]for x in q['compared']if x['cfg']!=q['cfg'])
        if mode=='original':
            out.extend([q['h'],q['i'],a+4*j,a+4*j+4,'configPropertyNativeName.word'+str(5+j)]for j in range(n))
    assert not W
    parts[mode]=len(P)
print(json.dumps(dict(counts=counts,parts=parts,proposed=sorted(out)),sort_keys=True,separators=(',',':')))
