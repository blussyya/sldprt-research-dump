"""Read the long block only where three internal markers and a named node agree."""
from collections import Counter, defaultdict
import json
import lzma
import math
from pathlib import Path
import struct
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 336)]
from arrays import inputs
from post_favourite_settings import IDENTITY, WIDE_EMPTY, literal_class

MARK = struct.pack('<Ii', 0, -1)
ONE = struct.pack('<d', 1.)
TRIPLE = struct.Struct('<3d')
SHIFTS = (-4, -2, 2, 4)
FIELDS = [
    (0, 8, 'firstMarkerUnknown'), (8, 158, 'beforeFirstOnesUnknown'),
    (158, 166, 'oneF64Unknown'), (166, 182, 'betweenFirstOnesUnknown'),
    (182, 190, 'oneF64Unknown'), (190, 198, 'beforeCStringUnknown'),
    (198, 202, 'emptyCString'), (202, 226, 'threeF64Unknown'),
    (226, 260, 'afterTripletUnknown'), (260, 268, 'oneF64Unknown'),
    (268, 318, 'beforeLastOneUnknown'), (318, 326, 'oneF64Unknown'),
    (326, 374, 'beforeLastMarkerUnknown'), (374, 382, 'lastMarkerUnknown')]


def anchors(b, x, at):
    return (x >= 2 and x+382 <= at-22
            and b[x:x+8] == b[x+374:x+382] == MARK
            and b[x+198:x+202] == WIDE_EMPTY)


def main(root, maps, lead_ins, target):
    scopes = defaultdict(list)
    with lzma.open(lead_ins, 'rt') as f:
        for row in json.load(f)['rows']:
            scopes[row[0], row[1]].append(row[3])
    counts = Counter()
    versions = defaultdict(Counter)
    proof = []
    for f in inputs(root, maps):
        h, c = f['sha'][:8], f['version']
        for s in f['streams']:
            i, b = s['id'], s['data']
            for at in scopes.pop((h, i), []):
                r = versions[c]
                r['namedLeadIns'] += 1
                matches = [at-n for n in (447, 451) if anchors(b, at-n, at)]
                if len(matches) != 1:
                    r['noUniqueBlock'] += 1
                    continue
                x, = matches
                n = at-x
                r['badModernCodeWidth'] += (c < 14000 or n != (447 if c < 17000 else 451))
                r['bodyAnchors'] += 1
                r['shiftedBlocks'] += sum(anchors(b, x+j, at) for j in SHIFTS)
                r['shiftedMiddleMarker'] += sum(b[x+198+j:x+202+j] == WIDE_EMPTY for j in SHIFTS)
                r['literalInside'] += literal_class(b, x, at-22)
                r['nonzeroPrecedingWord'] += b[x-2:x] != bytes(2)
                if c < 14000 or n != (447 if c < 17000 else 451) or b[x-2:x] != bytes(2):
                    continue
                if literal_class(b, x, at-22) or any(anchors(b,x+j,at) for j in SHIFTS):
                    continue
                r['matchesFavouriteMatrix'] += b[x+70:x+142] == IDENTITY
                r['matchesFavouriteCStrings'] += b[x+198:x+214] == WIDE_EMPTY*4
                r['matchesFavouriteSix'] += struct.unpack_from('<6d', b, x+150) == (0., 0., 0., 1., 0., 1.)
                if any(b[x+j:x+j+8] != ONE for j in (158, 182, 260, 318)):
                    r['differentOneFields'] += 1
                    continue
                v = TRIPLE.unpack_from(b, x+202)
                if not all(math.isfinite(t) for t in v):
                    r['nonfiniteTriplet'] += 1
                    continue
                components = sum(abs(t) > 1e-12 for t in v)
                r['tripletNonzeroComponents:'+str(components)] += 1
                spans = [[x+a, x+z, label] for a, z, label in FIELDS]
                spans.append([x+382, at-22, 'tailToNamedLeadInUnknown'])
                proof.append([h, i, c, at, x, components, spans])
                r['checkedBlock'] += 1
    assert not scopes
    for r in versions.values():
        counts.update(r)
    data = dict(counts=counts, versions=versions, rows=sorted(proof))
    target.write_bytes(lzma.compress(json.dumps(data, separators=(',', ':'), sort_keys=True).encode()))
    print(json.dumps(counts, indent=1, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
