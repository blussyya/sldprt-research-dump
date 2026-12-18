"""EXP-987. Locate the checked embedded native cache frames."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
import lzma
import sys
from pathlib import Path
import re
import struct

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP200'))
from extend import checked, merge, plan, read, write

spec = spec_from_file_location('previous_atlas', BASE / 'EXP984' / 'coverage.py')
atlas = module_from_spec(spec)
spec.loader.exec_module(atlas)

dest, source, root, maps = map(Path, sys.argv[1:])
wanted = defaultdict(set)
values=json.loads(lzma.decompress(source.read_bytes()))['rows']
sys.path.insert(0, str(BASE / 'EXP183'))
from arrays import inputs

by = defaultdict(list)
GUID = bytes.fromhex('231dd571da8148a2a85898b21b89ef99')
for q in values:
    if q.get('nodes') and q.get('terminated') and q['consumed']==q['length'] and q['prefix'] and q['followingZero']:
        by[q['file']].append(q)

def mark(d,i,a,z,label):
    assert a<z
    wanted[d[:8],i,None].add((a,z,'featureNativeCache.'+label,987,('outside','frame')))

for f in inputs(root,maps):
    d=f['sha']
    if d not in by:
        continue
    S={int(re.search(r'Config-(\d+)-ResolvedFeatures$', s['name'])[1]):s for s in f['streams']
       if s['type']=='Config-N-ResolvedFeatures' and re.search(r'Config-(\d+)-ResolvedFeatures$', s['name'])}
    for q in by.pop(d):
        s = S[q['configuration']]
        b, i, a, end = s['data'], s['id'], q['at'], q['frameEnd']
        assert b[a:a+16] == GUID and b[end-8:end] == bytes(8)
        assert b[a-10] == 0 and b[a-5] == 0
        assert struct.unpack_from('<I', b, a-9)[0] == end-a+5
        assert struct.unpack_from('<I', b, a-4)[0] == end-a
        for x, y, k in (
            (a-10, a-9, 'outerFlagUnknown'), (a-9, a-5, 'outerSize'),
            (a-5, a-4, 'frameFlagUnknown'), (a-4, a, 'frameSize'),
            (a, a+16, 'guid'), (end-8, end, 'zeroTerminator')
        ):
            mark(d, i, x, y, k)
        pos = a+16
        for x, z, length, size in q['chunks']:
            assert x == pos and z == x+8+size
            assert struct.unpack_from('<2I', b, x) == (length, size)
            mark(d, i, x, x+4, 'expandedSize')
            mark(d, i, x+4, x+8, 'compressedSize')
            mark(d, i, x+8, z, 'compressedXT')
            pos = z
        assert pos == end-8
assert not by

prior = json.loads((BASE / 'EXP984' / 'counts.json').read_text())
ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
deltas = [{(d, i, j): r for d, i, j, r in checked(n, 'delta') if j is None}
          for n in atlas.ATLAS_DELTAS]
conflicts = defaultdict(Counter)
added, refined = Counter(), Counter()
explicit = 0
changes = []
for digest, (_, _, _, _, streams) in read(186, 'atlas').items():
    d = digest[:8]
    for i, (kind, size, _) in enumerate(streams):
        key = (d, i, None)
        if not (proposals := wanted.pop(key, ())):
            continue
        assert kind=='Config-N-ResolvedFeatures'
        rr = ledger[d, i]
        for data in deltas:
            if patch := data.get(key):
                rr = merge(rr, patch, size)
        clip = plan(rr, proposals, conflicts)
        if clip:
            changes.append([d, i, None, clip])
        for a, z, label, _, previous in clip:
            n = z-a
            if previous == 'outside':
                added[label] += n
            else:
                refined[label] += n
            explicit += n * (atlas.labelled_unknown(label)-atlas.labelled_unknown(previous))
assert not wanted
n = sum(added.values())
remaining = Counter(prior['remainingBytes'])
remaining['extracted'] -= n
keys = ('remainingDownstreamIdData', 'remainingCMgr', 'remainingVisualStates',
        'remainingExpanded', 'remainingDisplayLists')
print(json.dumps(dict(deltaSHA256=write(dest, sorted(changes)), byLabel=added, conflicts=conflicts,
                      refinedByLabel=refined, newExtractedBytes=n, refinedExtractedBytes=sum(refined.values()),
                      remainingBytes=remaining, extractedExplicitUnknown=prior['extractedExplicitUnknown']+explicit,
                      expandedExplicitUnknown=prior['expandedExplicitUnknown'],
                      remainingResolvedFeatures=prior['remainingResolvedFeatures']-n,remainingCAMStream=prior['remainingCAMStream'],
                      **{k: prior[k] for k in keys}), indent=2, sort_keys=True))
