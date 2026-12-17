"""EXP-371. Follow appearance endings from four archive families."""
import gzip
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BASE / 'EXP370'))
from root_visual_component import STATE, TAIL, tail, wide
from visual_state_keys import inputs


def end(b, a, code):
    if code in TAIL:
        z = a + TAIL[code]
        return z if z <= len(b) else None
    if code != 19000 or a + 248 > len(b):
        return None
    p = a + 248
    for skip in (0, 0, 0, 0, 0, 4, 0, 28, 0, 8, 0, 0):
        x = wide(b, p + skip, len(b))
        if x is None:
            return None
        p = x[0]
    return p


def probe(b, a, code):
    z = end(b, a, code)
    if z is None:
        return None
    rows = tail(b, a, z, code)
    if rows is not None:
        return z, rows


def main(fixtures, maps, appearances, out):
    loaded = json.loads(gzip.decompress(appearances.read_bytes()))
    wanted = defaultdict(list)
    for d, i, code, _, _, _, _, _, offsets, _, _ in loaded:
        wanted[d, i].append((code, offsets[-1]))
    counts = defaultdict(Counter)
    cross = Counter()
    spans = []
    for f in inputs(fixtures, maps):
        d = f['sha']
        same = defaultdict(set)
        for s in f['streams']:
            k, b, i = s['type'], s['data'], s['id']
            if (d, i) not in wanted:
                continue
            c = counts[k]
            prior = -1
            for code, a in sorted(wanted.pop((d, i), []), key=lambda r: r[1]):
                if code not in TAIL and code != 19000:
                    c['outsideSaveCodes'] += 1
                    continue
                c['candidates'] += 1
                row = probe(b, a, code)
                if row is None:
                    continue
                z, ss = row
                if a < prior:
                    c['overlapping'] += 1
                    continue
                prior = z
                c['accepted'] += 1
                c['bytes'] += z - a
                c['strings'] += len(ss)
                c['shifted'] += sum(probe(b, a + delta, code) is not None for delta in (-2, 2))
                if k == 'VisualStates':
                    c['displayStateDeclarationAfter'] += b.startswith(STATE, z)
                    c['wordTwelveAfter'] += b.startswith(b'\x0c\0', z)
                same[hashlib.sha256(b[a:z]).digest()].add(k)
                spans.append([d, i, code, a, z, ss])
        if same:
            cross['withAcceptedTails'] += 1
            cross['perFileDistinctTails'] += len(same)
            cross['inMultipleFamilies'] += sum(len(k) >= 2 for k in same.values())
            cross['inFourFamilies'] += sum(len(k) == 4 for k in same.values())
    assert not wanted
    raw = json.dumps(sorted(spans), separators=(',', ':')).encode()
    out.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(byFamily=counts, crossArchive=cross,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
