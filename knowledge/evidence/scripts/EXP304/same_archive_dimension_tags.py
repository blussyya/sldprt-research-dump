"""EXP-304. Extend display dimension framing with known short tag pairs."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / 'EXP271'))
from display_handle_repeats import WIDTH, bounds, inputs, strings


def main(root, maps, prior, dest):
    witnessed = defaultdict(lambda: defaultdict(set))
    for row in json.loads(gzip.decompress(prior.read_bytes())):
        d, sid, code, a, body, views, settings, handle, child, cstrings, outer, inner = row
        witnessed[(d, sid)][(outer, inner)].add(a)
    totals = Counter()
    counts = defaultdict(Counter)
    ranges = []
    by_part = Counter()
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        c = counts[code]
        for sf in f['streams']:
            i, b = sf['id'], sf['data']
            tags = witnessed.get((d, i))
            if not tags:
                continue
            known = set().union(*tags.values())
            seen = set()
            for (outer, inner), previous in sorted(tags.items()):
                order = struct.pack('<H', outer)
                child = struct.pack('<H', inner)
                for m in re.finditer(re.escape(order), b):
                    a = m.start()
                    if a in known or a in seen:
                        continue
                    fit = bounds(b, a + 2, code)
                    if fit is None:
                        continue
                    p, n = fit
                    if not b.startswith(child, p):
                        continue
                    c['matchingTagPair'] += 1
                    h = p + 2
                    q = h + WIDTH[code]
                    tail = strings(b, q)
                    if tail is None:
                        c['badCStringBoundaries'] += 1
                        continue
                    seen.add(a)
                    z = tail[-1]
                    c['newPrefixes'] += 1
                    c['bytesInNewPrefixes'] += z - a
                    c['shiftedCStringStart'] += sum(strings(b, q + dx) is not None
                                                     for dx in (-2, 2))
                    by_part[(d[:8], i)] += 1
                    ranges.append([d, i, code, a, a + 2, a + 153, a + 157 + 4 * n,
                                   p, h, tail, outer, inner])
    for c in counts.values():
        totals.update(c)
    raw = json.dumps(sorted(ranges), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=totals, byCode=counts,
                          byArchive=[[d, i, n] for (d, i), n in sorted(by_part.items())],
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
