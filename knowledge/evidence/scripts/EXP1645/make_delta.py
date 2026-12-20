"""Build the narrow Config-N atlas changes from checked footer words."""
from collections import defaultdict
import json
import lzma
from pathlib import Path
import sys

data=json.loads(lzma.decompress(Path(sys.argv[1]).read_bytes()))
group=defaultdict(list)
per_tail=defaultdict(list)
for h,i,a,z,name in data['proposed']:
    assert z-a==4 and name in ('componentProperties.nativeBodyAtomLE32','componentProperties.nativeFaceNodeIdLE32')
    group[h,i].append([a,z,name,1645,'outside'])
    tail=z+4 if name.endswith('nativeBodyAtomLE32') else z
    per_tail[h,i,tail].append((a,z,name))
assert len(per_tail)==983
assert all(len(v)==2 and v[0][1]==v[1][0] for v in (sorted(x) for x in per_tail.values()))
print(json.dumps([[h,i,None,sorted(v)] for (h,i),v in sorted(group.items())],separators=(',',':')))
