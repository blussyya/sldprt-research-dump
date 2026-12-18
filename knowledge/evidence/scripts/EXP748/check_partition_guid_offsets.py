import collections
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

P = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(P/'EXP183'))
from arrays import inputs

want = collections.defaultdict(dict)
for d, name, local, kind, parts, refs in json.loads(Path(sys.argv[3]).read_text())['rows']:
    assert name not in want[d]
    assert kind=="Primary"
    want[d][name] = local, parts, refs
count = collections.Counter()
proof = []
pattern = re.compile(r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}')
for f in inputs(Path(sys.argv[1]), Path(sys.argv[2])):
    d = f['sha']
    if d not in want:
        continue
    sources = {s['name']: s for s in f['streams']}
    for name, (local, parts, refs) in want.pop(d).items():
        s, l = sources[name], sources[local]
        assert s['type'] == 'Config-N-ResolvedFeatures'
        assert local.endswith('Partition') and not local.endswith(('GhostPartition','ResolvedFeatures'))
        assert list(map(lambda x:x[:2],parts))==sorted(x[:2] for x in parts)
        assert all(0<=p<q<=len(l['data']) for p,q,n in parts)
        seen = set()
        for a,z,h,owner in refs:
            if owner and isinstance(owner[0],list):
                count['ambiguous'] += 1
                continue
            assert z-a==76 and z<=len(s['data']) and a>=0 and a not in seen
            seen.add(a)
            v=s['data'][a:z]
            assert v[:4]==b'\xff\xfe\xff\x24'
            decoded=v[4:].decode('utf-16-le')
            assert pattern.fullmatch(decoded) and sha256(decoded.encode()).hexdigest()==h
            assert owner[3]=='SW_INTERNAL_BODY_NAME' and owner[4] in (12,14)
            count['uniqueFace' if owner[4]==14 else 'uniqueBody'] += 1
            count['shiftedGuid']+=sum(s['data'][a+j:a+j+4]==v[:4] for j in (-2,2))
            proof.append([d[:8],s['id'],f['version'],a,z,l['id'],owner])
    count['matchedFiles'] += 1
count['matchedConfigs']=len({(r[0],r[1]) for r in proof})
assert not want
native_faces={(q[0],q[5],q[6][0],q[6][5]) for q in proof if q[6][4]==14}
native_bodies={(q[0],q[5],q[6][0],q[6][5]) for q in proof if q[6][4]==12}
count['distinctNativeFaceTargets']=len(native_faces)
count['distinctNativeBodyTargets']=len(native_bodies)
print(json.dumps(dict(counts=count,rows=sorted(proof)),indent=2,sort_keys=True))
