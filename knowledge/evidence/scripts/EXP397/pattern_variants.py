"""EXP-397. Read mixed sketch-pattern lists with flagged rows and class declarations."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (183, 188)]
from arrays import inputs, u16
from references import tag

MARK = re.compile(rb'\x39\x00\x00\x00[\x02\x03]\x00[\x00\x01]\x00\x00\x00\xfe\xff\x00\x00')


def record(data, mark):
    p = mark.start() - 28
    if p < 2 or data[p + 8:p + 12] != b'\xff' * 4:
        return None
    handles = []
    end = mark.end()
    limit = min(len(data), p + 280)
    try:
        for _ in range(2):
            end, name = tag(data, end, limit)
            if name[2] not in ('declaration', 'class', 'wideClass'):
                return None
            if data[end + 2:end + 10] != b'\xff' * 4 + bytes(4):
                return None
            handles.append([name, u16(data, end)])
            end += 10
        if end + 60 > len(data) or data[end + 8:end + 16] != b'\xff' * 8:
            return None
        tail = struct.unpack_from('<10H', data, end + 40)
    except (AssertionError, IndexError, ValueError, struct.error):
        return None
    return p, end + 60, end, u16(data, p + 34), handles, tail


def lists(data, c):
    records = {r[0]: r for m in MARK.finditer(data) if (r := record(data, m)) is not None}
    for a,r in sorted(records.items()):
        n = u16(data, a - 2)
        if r[-1][3] or not 0 < n <= 10000:
            continue
        z, rows = a, []
        for own in range(n):
            q = records.get(z)
            if q is None or q[-1][3] != own:
                break
            prev, succ = q[-1][1:3]
            if max(prev, succ) >= n:
                break
            rows.append(q)
            z = q[1]
        if len(rows) != n:
            c['incomplete'] += 1
            continue
        zero_ok = True
        one = False
        declarations = False
        for i, (p, q, _, flag, h, t) in enumerate(rows):
            prev, succ = t[1:3]
            both = rows[prev][-1][2] == i and rows[succ][-1][1] == i
            if not flag and not both:
                zero_ok = False
            if flag:
                one = True
            declarations |= any(k[0][2] == 'declaration' for k in h)
        if not zero_ok:
            c['nonreciprocalUnflagged'] += 1
            continue
        if not one and not declarations:
            c['sameLayoutAsFixedReader'] += 1
            continue
        for i, (p, q, hend, flag, h, t) in enumerate(rows):
            c['rows'] += 1
            prev, succ = t[1:3]
            reciprocal = rows[prev][-1][2] == i and rows[succ][-1][1] == i
            c['flagged'] += bool(flag)
            c['twoHandlesWithHeader3'] += u16(data, p + 32) == 3
            c['flaggedReciprocal'] += bool(flag and reciprocal)
            c['nonreciprocalUnflagged'] += bool(not flag and not reciprocal)
            c['flaggedPredecessorLater'] += bool(flag and prev > i)
            c['flaggedSuccessorImmediatelyLater'] += bool(flag and succ == i + 1)
            c['flaggedSuccessorSelfOrEarlier'] += bool(flag and succ <= i)
            c['inlineDeclarations'] += sum(k[0][2] == 'declaration' for k in h)
            c['variableWidthRows'] += q - p != 126
        c['lists'] += 1
        c['bytes'] += z - (a - 2)
        yield a - 2, z, rows


def main(fixtures, maps, out):
    counts = defaultdict(Counter)
    results = []
    for f in inputs(fixtures, maps):
        for s in f['streams']:
            if s['type'] == 'Config-N-ResolvedFeatures':
                code = f['version']
                for a, z, rs in lists(s['data'], counts[code]):
                    results.append([f['sha'], s['id'], code, a, z, rs])
    raw = json.dumps(sorted(results), separators=(',', ':')).encode()
    out.write_bytes(gzip.compress(raw, mtime=0))
    totals = Counter()
    for c in counts.values():
        totals.update(c)
    print(json.dumps(dict(totals=totals, byCode={v:c for v,c in counts.items() if c},
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
