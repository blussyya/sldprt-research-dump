"""EXP-373. Recover placements before a fixed default-name suffix."""
import gzip
import hashlib
import json
import math
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (203, 225, 226)]
from face_poses import close, dot, pose
from feature_nodes import inputs, xml
from placements import planes, transpose

NAME = bytes.fromhex('fffeff07') + 'Default'.encode('utf-16le')
INTRO = struct.pack('<HHI', 2, 4, 1)
TAIL = bytes(44) + b'\xff' * 16 + bytes(8)


def offsets(b, a):
    if a < 242 or a + len(NAME) > len(b) or not b.startswith(NAME, a):
        return
    if b[a - len(INTRO):a] != INTRO:
        return
    for flag in (0, 1):
        p = a - 167 - 72 * flag
        if b[p + 48] != flag:
            continue
        local, = struct.unpack_from('<H', b, p - 2)
        if not 0x8000 <= local < 0xffff:
            continue
        try:
            origin, normal, _, rotation, at, trans, end = pose(b, p)
        except (AssertionError, IndexError, struct.error):
            continue
        expect = tuple(-dot(origin, rotation[j::3]) for j in range(3))
        if not close(trans, expect) or not close(normal, rotation[2::3]):
            continue
        assert end == a - 53
        yield p - 2, p, at, end, origin, normal, rotation, trans, flag, math.dist(trans, expect)


def is_pose(b, p):
    try:
        o, n, _, r, _, t, _ = pose(b, p)
    except (AssertionError, IndexError, struct.error):
        return False
    return close(n, r[2::3]) and close(t, tuple(-dot(o, r[j::3]) for j in range(3)))


def main(root, maps, out):
    counts = defaultdict(Counter)
    rows = []
    max_error = 0.0
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        c = counts[code]
        lw = {}
        for s in f['streams']:
            if s['type'] != 'Config-N-LWDATA':
                continue
            try:
                lw[s['name'].rsplit('-', 1)[0].casefold()] = planes(s, code)
            except (AssertionError, IndexError, struct.error, UnicodeError):
                pass
        keys = next((s for s in f['streams'] if s['type'] in ('KeyWords', 'KeyWords__ZLB')), None)
        ids = {int(x.get('id')) for x in xml(keys) if x.get('id') and x.get('Name')}
        ids.discard(0)
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            local = lw.get(s['name'].rsplit('-', 1)[0].casefold(), {})
            b = s['data']
            prior_name = None
            for hit in re.finditer(re.escape(NAME), b):
                a, q = hit.span()
                c['nameCandidates'] += 1
                if a < 8 or b[a - 8:a] != INTRO:
                    continue
                c['introCandidates'] += 1
                matches = list(offsets(b, a))
                if len(matches) != 1:
                    continue
                tag, p, at, end, o, n, r, t, flag, err = matches[0]
                max_error = max(max_error, err)
                c['placements'] += 1
                c['rotationPresent'] += flag
                c['nonzeroTranslation'] += math.hypot(*t) > 1e-12
                c['wrongProjection'] += close(t, tuple(-dot(o, r[j*3:j*3+3]) for j in range(3)))
                c['wrongNormalAsRow'] += close(n, r[-3:])
                c['tailConstant'] += b.startswith(TAIL, q)
                high_u, low_u, high_v, low_v = struct.unpack_from('<4d', b, at + 33)
                c['boundsOrdered'] += high_u > low_u and high_v > low_v
                c['shiftedPosePasses'] += sum(is_pose(b, p + shift) for shift in (-2, 2))
                signatures = []
                for j, (oo, nn, rr, tt) in local.items():
                    if close(oo, o) and close(nn, n) and close(rr, r) and close(tt, t):
                        signatures.append(j)
                c['matchingLW'] += bool(signatures)
                c['uniqueLW'] += len(signatures) == 1
                if prior_name is not None:
                    c['sameValidatedSpacing'] += a - prior_name == 361 + 72 * flag
                prior_name = a
                pos = p - 108
                k, sec = struct.unpack_from('<2I', b, pos)
                indexed = k in ids and 700_000_000 <= sec <= 2_000_000_000
                c['earlierCandidateNamed'] += indexed
                c['earlierCandidateExactLW'] += indexed and k in signatures
                c['shiftedEarlierCandidateNamed'] += sum(
                    (v := struct.unpack_from('<2I', b, pos + shift))[0] in ids
                    and 700_000_000 <= v[1] <= 2_000_000_000 for shift in (-2, 2))
                rows.append([d, s['id'], code, tag, p, at, end, a, q, flag, b.startswith(TAIL, q)])
    data = json.dumps(sorted(rows), separators=(',', ':')).encode()
    out.write_bytes(gzip.compress(data, mtime=0))
    print(json.dumps(dict(byCode={k: v for k, v in counts.items() if v}, maxTranslationError=max_error,
                          rangesSHA256=hashlib.sha256(data).hexdigest()), indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
