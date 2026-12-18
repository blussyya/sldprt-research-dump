"""Read the counted settings list after the thread-reference class header."""
import base64
from collections import Counter, defaultdict
from hashlib import sha256
import json
import math
from pathlib import Path
import struct
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE / 'EXP222'))
from equations import declare, inputs, string

MANAGER = declare('moCThreadRefMgr_c')
HOLDER = declare('moCThreadRefEntHolder_c')
VIEWS = declare('moPrtExplViewManager_c')
BEND = declare('moBendNoteFormat_c')
IDENTITY = tuple(float(j in (0, 4, 8)) for j in range(9))
FIELD_ERROR = (AssertionError, UnicodeError, ValueError, IndexError, struct.error)


def original(root, maps):
    for part in inputs(root, maps):
        for stream in part['streams']:
            if stream['type'] != 'Config-N':
                continue
            b = stream['data']
            a = b.find(MANAGER)
            if a < 0:
                continue
            p = a + len(MANAGER)
            z = b.find(VIEWS, p)
            yield part['sha'], part['version'], stream['id'], a, z, b[p:z] if z >= 0 else None


def net(lines):
    for line in lines:
        h, c, i, a, z, b = json.loads(line)
        yield h, c, i, a, z, base64.b64decode(b, validate=True) if b is not None else None


def word(b, p):
    return struct.unpack_from('<I', b, p)[0]


def settings(b, a):
    assert word(b, a) == 1
    p = a + 12
    first = struct.unpack_from('<11d', b, p)
    assert all(math.isfinite(x) for x in first)
    q = p + 148
    s1, _ = string(b, q)
    s2, _ = string(b, s1)
    t = s2 + 28
    rotation = struct.unpack_from('<9d', b, t)
    assert all(math.isfinite(x) for x in rotation)
    assert max(abs(sum(rotation[3 * i + k] * rotation[3 * j + k] for k in range(3)) -
                   float(i == j)) for i in range(3) for j in range(3)) <= 1e-12
    end = t + 82
    assert end <= len(b)
    return end, dict(start=a, firstDoubles=[p, p + 88], firstString=[q, s1],
                     secondString=[s1, s2], identity=rotation == IDENTITY,
                     matrix=[t, t + 72], end=end)


def read_list(b, q):
    a, n = struct.unpack_from('<II', b, q)
    assert a in (0, 1) and n <= 64
    if a == 0:
        assert n == 0 and len(b) == q + 12 and not any(b)
    p = q + 8
    active = []
    slots = []
    for _ in range(n):
        x = word(b, p)
        if x not in (0, 1) and active and word(b, p - 4) == 1:
            p -= 4
            slots[-1]['end'] = p
            x = 1
        assert x in (0, 1)
        if x == 0:
            slots.append(dict(start=p, end=p + 4, inactive=True))
            p += 4
        else:
            p, slot = settings(b, p)
            active.append(slot)
            slots.append(slot)
    if p > len(b):
        raise AssertionError('List extends past the next class')
    return a, p, active, slots


def check(fixtures):
    totals = Counter()
    by_code = defaultdict(Counter)
    records = []
    for h, c, i, a, z, b in fixtures:
        record = dict(file=h, code=c, stream=i, manager=a, views=z)
        counts = by_code[c]
        counts['managers'] += 1
        records.append(record)
        if b is None:
            counts['withoutBoundedFollowingClass'] += 1
            record['state'] = 'followingClassNotBounded'
            continue
        q = 15 if c <= 14000 else 19 if c == 15000 else 23
        record.update(length=len(b), headerAt=q, digest=sha256(b).hexdigest())
        if any(b[:q]):
            kind = 'referenceHolder' if HOLDER in b else 'bendNote' if BEND in b else 'other'
            counts['nonzeroPrefix_' + kind] += 1
            record['state'] = 'nonzeroPrefix_' + kind
            continue
        try:
            tag, p, active, slots = read_list(b, q)
        except FIELD_ERROR:
            counts['unreadItems'] += 1
            record['state'] = 'unreadItems'
            continue
        counts['checkedLists'] += 1
        counts['zeroSelector'] += tag == 0
        counts['slots'] += len(slots)
        counts['active'] += len(active)
        counts['identity'] += sum(x['identity'] for x in active)
        counts['itemsWithSharedMarker'] += sum(x.get('matrix', [0, 0])[1] + 6 == x['end']
                                               for x in active)
        counts['noResidual'] += p == len(b)
        counts['fourResidualZeroBytes'] += b[p:] == bytes(4)
        counts['fourResidualNonzeroBytes'] += len(b[p:]) == 4 and any(b[p:])
        counts['eightResidualZeroBytes'] += b[p:] == bytes(8)
        for shift in (-2, 2):
            try:
                t, e, shifted, ss = read_list(b, q + shift)
                counts['shiftedSameNonemptyBoundary'] += bool(active and
                                                             len(shifted) == len(active) and e == p)
            except FIELD_ERROR:
                pass
        record.update(state='checked', selector=tag, end=p, slots=slots, afterList=len(b) - p)
    for c in by_code.values():
        totals.update(c)
    return dict(counts=totals, bySaveCode=by_code, records=sorted(
        records, key=lambda r: (r['file'], r['stream'], r['manager'])))


if __name__ == '__main__':
    with open(sys.argv[3]) as lines:
        result = dict(original=check(original(*map(Path, sys.argv[1:3]))), net=check(net(lines)))
    print(json.dumps(result, sort_keys=True, indent=1))
