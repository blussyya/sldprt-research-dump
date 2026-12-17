"""EXP-331. Locate copied document bodies that begin with two short references."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (203, 330)]
from feature_nodes import inputs
from external_document_spans import WIDE

HEADER = struct.Struct('<3HBHI')


def main(root, maps, input_ranges, dest):
    witnesses = defaultdict(list)
    for d, i, _, _, _, _, body, extra, p, z in json.loads(gzip.decompress(input_ranges.read_bytes())):
        witnesses[d, i].append((body, extra, p, z))
    counts = defaultdict(Counter)
    rows, stream_totals = [], []
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        c = counts[code]
        for s in f['streams']:
            group = witnesses.get((d, s['id']))
            if not group:
                continue
            b = s['data']
            start_count = len(rows)
            candidates = defaultdict(dict)
            for a, inline, p, z in group:
                stamp = struct.unpack_from('<I', b, a + 3)[0]
                ref = b[a + 7:z]
                config_distance = p - (a + 7)
                expected_flag = b[a]
                if len(ref) < 21:
                    continue
                for hit in re.finditer(re.escape(ref), b[a + 7:]):
                    q = a + 7 + hit.start()
                    pos = q - HEADER.size
                    if pos <= z or pos < 0:
                        continue
                    dtype, left, right, flag, zero, st = HEADER.unpack_from(b, pos)
                    if not 0x8000 <= dtype < 0xffff or not (0 < left < 0x7fff and 0 < right < 0x7fff):
                        continue
                    if flag != expected_flag or zero:
                        continue
                    candidates[dtype][pos] = (q, q + config_distance, q + len(ref), a, st == stamp)
            c['distinctCandidateTags'] += len(candidates)
            for dtype, positions in candidates.items():
                if len(positions) < 3:
                    c['fewerThanThreeCopies'] += len(positions)
                    continue
                c['copyTags'] += 1
                for pos, (q, p, z, a, same_stamp) in sorted(positions.items()):
                    c['sameBodyCopies'] += 1
                    c['sameStampWord'] += same_stamp
                    c['bytes'] += z - pos
                    c['shiftedConfigPrefix'] += sum(b[p + off:p + off + 3] == WIDE for off in (-2, 2))
                    rows.append([d, s['id'], code, pos, q, p, z, a])
            n = len(rows) - start_count
            if n:
                c['streamsWithCopies'] += 1
                stream_totals.append([d[:8], s['id'], code, n])
    tot = Counter()
    for c in counts.values():
        tot.update(c)
    raw = json.dumps(sorted(rows), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=tot, byCode=counts, streams=sorted(stream_totals),
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
