"""EXP-499. Balance serialized object indices between sketch region and chain classes."""
from bisect import bisect_left
from collections import Counter
from pathlib import Path
import json
import lzma
import re
import struct
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE/'EXP486'))
from regions import C, R, arrays, chains, compare, group, inputs, permutations, recover, slots, u16
from chains import closed, entities, records


def previous():
    result = {}
    for prefix in ('original', 'independent'):
        f = BASE/f'EXP486/{prefix}.json.xz'
        for d, i, _, a, z, *_ in json.loads(lzma.decompress(f.read_bytes()))['tables']:
            result[d, i, a] = z
    return result


def chain_reuse(b, first, ends, by_p):
    possible = Counter()
    for _, _, _, _, opts in records(b, first):
        kinds = set()
        for p, _, tag, ids in opts:
            if tag == 0xffff:
                continue
            index = bisect_left(ends, p)-1
            if index >= 0 and closed(ids, by_p[index]) is True:
                kinds.add(tag)
        if len(kinds) == 1:
            possible.update(kinds)
    return next(iter(possible)) if len(possible) == 1 else None


def archive(b, code, digest, stream, already):
    stats = Counter()
    rows, witnesses = [], []
    literals = [m.start()-4 for m in re.finditer(re.escape(R), b)]
    if not literals:
        return stats, rows, witnesses
    ordinary = list(arrays(b, code))
    repaired, _ = recover(b, code, ordinary)
    all_sketches = sorted(ordinary + [x[0] for x in repaired], key=lambda x: x[1])
    ends = [x[1] for x in all_sketches]
    endpoints = [entities(b, x)[0] for x in all_sketches]
    seen = set()
    for a in literals:
        z, regions, old, outer = group(b, a, code)
        next_group = chains(b, z)
        if not next_group:
            continue
        chain_rows = next_group[-1]
        first = chain_rows[0][0]
        if not b.startswith(C, first):
            continue
        if len(chain_rows) >= 2:
            k = u16(b, chain_rows[1][0])
            stats['chainTagFromCountedGroup'] += 1
        else:
            k = chain_reuse(b, first, ends, endpoints)
            if k is None:
                continue
            stats['chainTagFromLaterTopology'] += 1
        if not 0x8000 <= k < 0xffff:
            continue
        # Count each region and its inner list, then each non-null handle.
        # A handle declaration allocates both a class and an instance.
        allocated = sum(2 + sum((1+isinstance(tag, str)) if tag else 0
                                 for _, _, tag, _ in rr) for _, _, _, rr in regions)
        predicted = k-(1+allocated)
        if not 0x8000 <= predicted < 0xffff:
            continue
        stats['witnesses'] += 1
        if old is not None:
            stats['insideLiteralList'] += 1
            stats['indexAgreesInsideLiteralList'] += predicted == old
        else:
            stats['singleRegionWitnesses'] += 1
        witnesses.append((digest, stream, code, a, z, outer, k, allocated, predicted, old))
        for m in re.compile(re.escape(struct.pack('<H', outer))).finditer(b, z):
            p = m.start()
            if p+14 > len(b):
                continue
            n, tag, nested = struct.unpack_from('<3H', b, p+2)
            if not 1 <= n < 3000 or nested != outer or abs(tag-predicted) > 1:
                continue
            try:
                q, body, _, _ = group(b, p, code, tag)
            except (AssertionError, ValueError, IndexError, UnicodeError, struct.error):
                continue
            if tag != predicted:
                stats['shiftedTagBodies'] += 1
                continue
            if p in seen:
                continue
            seen.add(p)
            stats['bodies'] += 1
            stats['regions'] += n
            stats['bytes'] += q-p
            old_end = already.get((digest,stream,p))
            if old_end is not None:
                assert old_end == q
                stats['knownGroupAgrees'] += 1
                continue
            stats['newBodies'] += 1
            stats['newRegions'] += n
            stats['newBytes'] += q-p
            suffix = chains(b, q)
            if suffix:
                stats['newBodiesWithFollowingChains'] += 1
                index = bisect_left(ends, p)-1
                if index >= 0:
                    cyclic_keys = set()
                    for _, _, ids in suffix[-1]:
                        cyclic_keys.update(permutations(list(ids)))
                    check = Counter()
                    compare(check, body, cyclic_keys, slots(b, all_sketches[index]))
                    stats['newRegionsWithSameChainCycle'] += check['regionsWithChainAgreement']
            rows.append((digest, stream, code, p, q, body, 'derivedClassTag',
                         suffix[:2] if suffix else None))
    ordered = sorted(rows, key=lambda r: r[3])
    assert all(a[4] <= b[3] for a, b in zip(ordered, ordered[1:]))
    return stats, ordered, witnesses


def main(root, maps):
    totals = Counter()
    result, indices = [], []
    old = previous()
    for f in inputs(root,maps):
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            found, rows, witnesses = archive(s['data'], f['version'], f['sha'][:8], s['id'], old)
            totals.update(found)
            result.extend(rows)
            indices.extend(witnesses)
    print(json.dumps(dict(counts=totals, tables=sorted(result), witnesses=sorted(indices)),
                     indent=2, sort_keys=True))


if __name__=='__main__':
    main(*map(Path, sys.argv[1:3]))
