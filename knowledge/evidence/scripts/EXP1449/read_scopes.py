"""Compare bounded RF values with History at the published atlas revision."""
from collections import Counter, defaultdict
import hashlib
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import struct
import sys
import zlib

S, ROOT = map(Path, sys.argv[1:3])
spec = spec_from_file_location('published_atlas', S/'EXP1305/coverage.py')
P = module_from_spec(spec)
spec.loader.exec_module(P)
sys.path[:0] = [str(S/x) for x in ('EXP1220', 'EXP567')]
from check_legacy_release_prefixes import history_versions
from standalone_topology_prefixes import prefix

sha = lambda b: hashlib.sha256(b).hexdigest()
atlas = P.read(186, 'atlas')
lookup = {(h[:8], i): (h, kind, size)
          for h, (_, _, _, _, ss) in atlas.items()
          for i, (kind, size, _) in enumerate(ss) if kind == 'Config-N-ResolvedFeatures'}
ledger = {(h, i): r for h, i, r in P.read(186, 'ledger') if (h, i) in lookup}
for exp in P.ATLAS_DELTAS:
    for h, i, section, delta in P.checked(exp, 'delta'):
        if section is None and (h, i) in lookup:
            ledger[h, i] = P.merge(ledger[h, i], delta, lookup[h, i][2])

wanted={
 ('checkedCopiedName.nativeWord7','parameterRelease.savedRelease'),
 ('copiedNamingLink.savedSecond','parameterRelease.savedRelease'),
 ('copiedNamingLink.savedSecond','topologyReference.shortTag'),
 ('copiedNamingLink.savedSecond','topologyComponent.innerTag'),
 ('parameterDisplayTail.emptyCString','feature.name'),
 ('feature.tail','topologyComponent.innerTag'),
}
gaps=defaultdict(list)
for (h,i), chain in ledger.items():
    full=lookup[h,i][0]; code=atlas[full][0]
    for j,(a,z,tag,*_) in enumerate(chain):
        if tag!='outside' or j==0 or j+1==len(chain):
            continue
        k=(chain[j-1][2],chain[j+1][2])
        if k in wanted:
            gaps[k].append([full,i,code,a,z])
print(json.dumps([dict(left=k[0],right=k[1],rows=sorted(v),bytes=sum(r[4]-r[3]for r in v))
                  for k,v in sorted(gaps.items())],separators=(',',':')))
