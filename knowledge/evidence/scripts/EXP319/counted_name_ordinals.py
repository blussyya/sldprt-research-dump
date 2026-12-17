"""EXP-319. Check counted sequences of repeated naming links and ordinals."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (203, 204, 266, 268)]
from feature_nodes import inputs, xml
from short_reference_prefixes import KEY, short, u16
from topology_naming_rows import naming

LINK = struct.Struct('<HHII')


def decode(b, at, templates):
    if at < 0 or at + 40 > len(b) or not short(u16(b, at + 4)):
        return None
    count = struct.unpack_from('<I', b, at)[0]
    if not 4 <= count <= 10000 or at + 20 * count > len(b):
        return None
    a = at + 4
    ctx = u16(b, a + 2)
    if not 0 < ctx < 0x7fff:
        return None
    link = LINK.unpack_from(b, a + 4)
    pair = link[:2]
    if link[2:] not in templates.get(pair, ()):
        return None
    p = a + 16
    header = b[p:p + 16]
    if not short(u16(b, p)) or u16(b, p + 2) != ctx:
        return None
    if b[p + 4:p + 16] != b[a + 4:a + 16]:
        return None
    for i in range(1, count):
        if b[p:p + 16] != header or struct.unpack_from('<I', b, p + 16)[0] != i:
            return None
        p += 20
    if b[p:p + 16] == header:
        return None
    return count, p, link[2], u16(b, a) == u16(b, a + 16)


def main(root, maps, dest):
    rows = []
    counts = defaultdict(Counter)
    counts_by_length = Counter()
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        c = counts[code]
        streams = {s['type']: s for s in f['streams']}
        keys = streams.get('KeyWords', streams.get('KeyWords__ZLB'))
        labels = {int(x.get('id')) for x in xml(keys) if x.get('id')}
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b = s['data']
            known = defaultdict(set)
            for hit in re.finditer(re.escape(KEY), b):
                h = hit.start() - 20
                if h < 2 or h + 38 > len(b) or u16(b, h + 36):
                    continue
                a, v, k = struct.unpack_from('<3I', b, h)
                if (a, v) not in ((1, 0), (0xffffffff, 0xffffffff)) or not 1 <= k <= 4096:
                    continue
                z = h + 38
                while (r := naming(b, z)) is not None:
                    z += 20
                    tag, doc, i, sec = r
                    if i in labels and 700_000_000 <= sec <= 2_000_000_000:
                        known[tag, doc].add((i, sec))
            before = len(rows)
            for tag, doc in sorted(known):
                for hit in re.finditer(re.escape(struct.pack('<2H', tag, doc)), b):
                    a = hit.start() - 8
                    v = decode(b, a, known)
                    if v is None:
                        continue
                    n, end, feature, same_tag = v
                    c['lists'] += 1
                    c['items'] += n
                    c['bytes'] += end - a
                    c['headAndRepeatSameTag'] += same_tag
                    c['shiftedByTwo'] += sum(decode(b, a + j, known) is not None for j in (-2, 2))
                    counts_by_length[n] += 1
                    rows.append([d, s['id'], code, a, end, n, feature])
            c['streamsWithLists'] += len(rows) > before
    total = Counter()
    for c in counts.values():
        total.update(c)
    raw = json.dumps(sorted(rows), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=total, byCode=counts, sizes=counts_by_length,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
