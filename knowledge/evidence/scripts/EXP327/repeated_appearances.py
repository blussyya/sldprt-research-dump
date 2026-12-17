"""EXP-327. Check appearance bodies in configuration and display archives."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (191, 203, 317)]
from feature_nodes import inputs
from component_appearance import WIDE, appearance, wide

NAME = b'moVisualProperties_c'
CLASS = struct.pack('<3H', 0xffff, 1, len(NAME)) + NAME
FAMILIES = ('Config-N', 'DisplayLists', 'CMgr', 'VisualStates')


def prefix(b, p):
    if p < 12 or p > len(b) - 4:
        return None
    color, flag, _ = struct.unpack_from('<3I', b, p - 12)
    if flag > 16:
        return None
    first = wide(b, p, len(b))
    if first is None:
        return None
    second = wide(b, first[0], len(b))
    if second is None:
        return None
    q = second[0]
    if q + 32 > len(b):
        return None
    v = struct.unpack_from('<4d', b, q)
    if v[0] != 1 or not all(-1 <= x <= 1 for x in v[1:]):
        return None
    return color, first[0], q, q + 32


def main(root, maps, dest):
    by_code = defaultdict(Counter)
    by_family = defaultdict(Counter)
    records = []
    distinct = Counter()
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        same = defaultdict(Counter)
        for s in f['streams']:
            family = s['type']
            if family not in FAMILIES:
                continue
            b = s['data']
            c = Counter()
            last = 0
            for h in re.finditer(re.escape(WIDE), b):
                p = h.start()
                v = prefix(b, p)
                if v is None:
                    continue
                rgb, first, second, t = v
                c['prefixes'] += 1
                body = appearance(b, t, len(b))
                if body is None:
                    continue
                offsets, _, lead = body
                end = offsets[-1]
                start = p - 12
                if start < last:
                    c['overlappingCandidate'] += 1
                    continue
                last = end
                q = offsets[3]
                packed = struct.unpack_from('<I', b, q + 1)[0]
                c['confirmedBodies'] += 1
                c['locatedBodyBytes'] += end - start
                c['extended' if lead else 'compact'] += 1
                c['sameRGB'] += packed == (rgb & 0xffffff)
                declared = start >= len(CLASS) and b[start - len(CLASS):start] == CLASS
                c['literalClass'] += declared
                c['shiftedPrefix'] += sum(prefix(b, p + shift) is not None for shift in (-2, 2))
                c['shiftedName'] += sum(b[offsets[2] + shift:offsets[2] + shift + 3] == WIDE
                                        for shift in (-2, 2))
                digest = hashlib.sha256(b[start:end]).digest()
                same[digest][family] += 1
                records.append([d, s['id'], code, start, p, first, second, t, offsets, lead, declared])
            by_code[code].update(c)
            by_family[family].update(c)
        if same:
            distinct['files'] += 1
            distinct['distinctBodies'] += len(same)
            distinct['bodiesInMultipleFamilies'] += sum(len(k) > 1 for k in same.values())
            distinct['bodiesInAllFourFamilies'] += sum(len(k) == 4 for k in same.values())
            distinct['instancesInMultipleFamilies'] += sum(sum(k.values()) for k in same.values()
                                                            if len(k) > 1)
    total = Counter()
    for c in by_code.values():
        total.update(c)
    raw = json.dumps(sorted(records), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(totals=total, byCode=by_code, byFamily=by_family,
                          crossArchiveChecks=distinct,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
