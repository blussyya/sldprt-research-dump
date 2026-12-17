"""EXP-318. Find copied naming links outside checked topology prefixes."""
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
from short_reference_prefixes import KEY, u16
from topology_naming_rows import indexed_seconds, naming

LINK = struct.Struct('<HHII')


def main(root, maps, dest):
    saved = defaultdict(list)
    examples = []
    by_code = defaultdict(Counter)
    for f in inputs(root, maps):
        digest, code = f['sha'], f['version']
        c = by_code[code]
        streams = {s['type']: s for s in f['streams']}
        keys = streams.get('KeyWords', streams.get('KeyWords__ZLB'))
        names = {(int(x.get('id')), x.get('Name')) for x in xml(keys)
                 if x.get('id') and x.get('Name')}
        ids = {i for i, _ in names}
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b = s['data']
            node_time = indexed_seconds(b, code, names)
            starts = defaultdict(set)
            templates = defaultdict(set)
            for hit in re.finditer(re.escape(KEY), b):
                h = hit.start() - 20
                if h < 2 or h + 38 > len(b):
                    continue
                first, second, kind = struct.unpack_from('<3I', b, h)
                if (first, second) not in ((1, 0), (0xffffffff, 0xffffffff)):
                    continue
                if not 1 <= kind <= 4096 or u16(b, h + 36):
                    continue
                z = h + 38
                while (r := naming(b, z)) is not None:
                    tag, doc, ident, stamp = r
                    if ident in ids and 700_000_000 <= stamp <= 2_000_000_000:
                        starts[tag, doc].add(z + 4)
                        templates[tag, doc].add((ident, stamp))
                    z += 20
            n = 0
            by_stream = Counter()
            for pair, start_set in sorted(starts.items()):
                pool = templates[pair]
                distinct_ids = {i for i, _ in pool}
                if len(distinct_ids) < 2 or len(start_set) < 3:
                    continue
                exact_node = {(i, v) for i, v in pool if v in node_time.get(i, ())}
                c['witnessPairs'] += 1
                c['anchorLinks'] += len(start_set)
                c['witnessPairsWithExactNodeSecond'] += bool(exact_node)
                mark = struct.pack('<2H', *pair)
                for hit in re.finditer(re.escape(mark), b):
                    a = hit.start()
                    if a in start_set or a + LINK.size > len(b):
                        continue
                    item = LINK.unpack_from(b, a)[2:]
                    if item not in pool:
                        c['otherWithKnownId'] += item[0] in ids
                        continue
                    ident, stamp = item
                    c['repeatedLinks'] += 1
                    c['reportedBytes'] += LINK.size
                    c['storedSecondExact'] += item in exact_node
                    c['hasAnyExactNodeWitness'] += bool(exact_node)
                    c['shiftedSecondPlusOne'] += (ident, stamp + 1) in pool
                    c['shiftedSecondMinusOne'] += (ident, stamp - 1) in pool
                    c['shiftedIdPlusOne'] += (ident + 1, stamp) in pool
                    c['shiftedIdMinusOne'] += (ident - 1, stamp) in pool
                    for shift in (-2, 2):
                        p = a + shift
                        if p >= 0 and p + LINK.size <= len(b):
                            v = LINK.unpack_from(b, p)
                            c['shiftedStart'] += v[:2] == pair and v[2:] in pool
                    n += 1
                    by_stream['exactNodeSecond'] += item in exact_node
                    saved[digest, s['id'], code].append((a, ident))
            if n:
                c['streamsWithMatches'] += 1
                examples.append([digest[:8], s['id'], code, n, by_stream['exactNodeSecond']])
    total = Counter()
    for c in by_code.values():
        total.update(c)
    rows = []
    for key, links in sorted(saved.items()):
        links.sort()
        offsets, ids = zip(*links)
        deltas = [offsets[0], *(y - x for x, y in zip(offsets, offsets[1:]))]
        rows.append([*key, deltas, ids])
    raw = json.dumps(rows, separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=total, byCode=by_code, streams=sorted(examples),
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
