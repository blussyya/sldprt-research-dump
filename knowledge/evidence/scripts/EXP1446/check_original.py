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
gaps = defaultdict(lambda: defaultdict(list))
ranking = Counter()
for (short, i), chain in ledger.items():
    h = lookup[short, i][0]
    for j, (a, z, field, *_) in enumerate(chain):
        if field != 'outside':
            continue
        prior = chain[j-1][2] if j else ''
        next0 = chain[j+1][2] if j+1 < len(chain) else ''
        ranking[prior, next0] += z-a
        if next0 == 'topologyReference.shortTag' and z-a >= 22:
            gaps[h][i].append((a, z, prior))
found, seen, proof, rejected = set(), set(), [], []
st = Counter()
digests = {}
for f in ROOT.rglob('*'):
    if f.suffix.lower() != '.sldprt' or 'not-a-part' in f.parts or '.git' in f.parts:
        continue
    raw = f.read_bytes()
    h = sha(raw)
    if h not in atlas or h in seen:
        continue
    seen.add(h)
    if h not in gaps:
        continue
    c, container, size, spans, table = atlas[h]
    assert size == len(raw)
    hs = [i for i, row in enumerate(table) if row[0] == 'History']
    if len(hs) != 1:
        st['missingHistory'] += 1
        continue
    [hi] = hs
    ids = set(gaps[h]) | {hi}
    chunks = defaultdict(list)
    for a, z, kind, *extra in spans:
        if not extra or extra[0] not in ids:
            continue
        if kind == 'deflate':
            chunks[extra[0]].append((0, zlib.decompress(raw[a:z], -15)))
        if kind in ('stream', 'miniStream'):
            chunks[extra[0]].append((extra[1], raw[a:z]))
    data = {}
    for i in ids:
        off = 0
        part = bytearray()
        for p, b in sorted(chunks[i]):
            assert p == off
            part.extend(b)
            off += len(b)
        assert off == table[i][1]
        data[i] = bytes(part)
    history = {q for q in history_versions(data[hi]) if 0 < q <= c}
    st['historyFiles'] += 1
    for i, rows in gaps[h].items():
        b = data[i]
        u = lambda p: struct.unpack_from('<I', b, p)[0]
        for a, z, prior in rows:
            st['boundedGaps'] += 1
            if not prefix(b, z+2):
                st['rightPrefixRefused'] += 1
                continue
            if b[z-22:z-12] != bytes(10) or b[z-8:z] != bytes(8) or not u(z-12):
                continue
            t = u(z-12)
            st['nonzeroMarker'] += 1
            for i0 in (i, hi):
                digests[h, i0] = [h,i0,table[i0][0],len(data[i0]),sha(data[i0])]
            if t not in history:
                rejected.append([h,i,z-12,c,t,sorted(history)])
                continue
            st['matched'] += 1
            st['earlier'] += t < c
            st['shifted'] += sum(
                b[z-22+j:z-12+j] == bytes(10) and b[z-8+j:z+j] == bytes(8)
                and u(z-12+j) in history for j in (-4,-2,2,4))
            proof.append([h, i, z-12, c, t, prior, z-a])
    found.add(h)
assert seen == set(atlas), (len(seen), len(atlas))
assert found == set(gaps), (len(found), len(gaps))
j = dict(stats=st, boundedFamilies=[[*k,n]for k,n in ranking.most_common(15)],
         rows=sorted(proof), rejected=sorted(rejected), streams=sorted(digests.values()))
print(json.dumps(j, sort_keys=True, separators=(',',':')))
