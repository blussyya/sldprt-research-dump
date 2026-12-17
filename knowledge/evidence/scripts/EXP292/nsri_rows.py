"""EXP-292. Locate NSri rows and check the live feature IDs."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (191, 203)]
from feature_nodes import body, candidates, clock, features_tag, history, inputs, xml
from manager import headers, string, u32

CSTRING = bytes.fromhex('fffeff')
MARK = b'NSri' + (CSTRING + b'\0') * 3


def main(root, maps, dest):
    counts = Counter()
    kinds = Counter()
    locations = []
    status = []
    distinct_pairs = set()
    for f in inputs(root, maps):
        counts['parts'] += 1
        ts = {s['type']: s for s in f['streams']}
        for s in f['streams']:
            b = s['data']
            xx = list(re.finditer(MARK, b)) if b'NSri' in b else []
            if not xx:
                continue
            kinds[s['type']] += len(xx)
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            code, d, sid = f['version'], f['sha'], s['id']
            cfgs = {r[6] for r in headers(ts['CMgrHdr2']['data'], code)[0]}
            stamps = defaultdict(set)
            keys = ts.get('KeyWords', ts.get('KeyWords__ZLB'))
            key_pairs = {(int(x.get('id')), x.get('Name')) for x in xml(keys)
                         if x.get('id') and x.get('Name')}
            for a, z, i, name in candidates(b, features_tag(b)):
                if (i, name) not in key_pairs:
                    continue
                n, _ = body(b, z, len(b), code)
                if n:
                    stamps[i].add(clock(b, n[2] + 46))
            _, history_dates = history(ts['History'])
            features = ts.get('Features', ts.get('Features__ZLB'))
            creation = {int(x.get('swCreationTime')) for x in xml(features)
                        if x.get('swCreationTime')}
            rows = defaultdict(list)
            for m in xx:
                a = m.start()
                p = a + 34
                if not b.startswith(CSTRING, p):
                    counts['noCString'] += 1
                    continue
                z, config = string(b, p)
                if z + 28 > len(b):
                    counts['shortFields'] += 1
                    continue
                i, second, item = struct.unpack_from('<III', b, z + 16)
                if config not in cfgs or b[z:z + 16] != bytes(16) or i not in stamps:
                    counts['noWitness'] += 1
                    continue
                counts['rows'] += 1
                counts['locatedBytes'] += z + 28 - a
                counts['shiftedIdMatches'] += sum(u32(b, z + 16 + k) in stamps for k in (-2, 2))
                counts['secondWordMatchesNode'] += second in stamps[i]
                counts['secondWordBeforeEveryNode'] += second < min(stamps[i])
                counts['secondWordMatchesHistory'] += second in history_dates
                counts['secondWordMatchesFeatureCreation'] += second in creation
                counts['allFFLastFourBeforeName'] += b[p - 4:p] == bytes.fromhex('ffffffff')
                distinct_pairs.add((d, sid, i, second))
                rows[i].append((a, z, item))
                locations.append([d, sid, code, a, p, z, z + 16, z + 28, i, item])
            for i, items in rows.items():
                n = len(items) // 2
                if n < 2 or len(items) != 2 * n:
                    continue
                left, right = items[:n], items[n:]
                extents = [left[0][0], left[-1][1] + 28, right[0][0], right[-1][1] + 28]
                comparable = sum(a[2] == b[2] for a, b in zip(left, right))
                l = Counter(row[2] for row in left)
                r = Counter(row[2] for row in right)
                status.append([d[:8], sid, i, n, extents, comparable,
                               sum((l & r).values()), len(l), len(r)])
    counts['distinctIdAndSecondPairs'] = len(distinct_pairs)
    raw = json.dumps(sorted(locations), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(counts=counts, signatureOccurrences=kinds, splitRuns=status,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
