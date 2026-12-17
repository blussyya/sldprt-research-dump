"""EXP-268. Match topology naming fields to a feature node in the same archive."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (203, 204, 266)]
from feature_nodes import candidates, clock, features_tag, inputs, xml
from child_lists import candidates2
from short_reference_prefixes import KEY, short, u16

NAMING = struct.Struct('<HHHHII')


def indexed_seconds(b, code, names):
    seconds = defaultdict(set)
    nodes = [(a, z, k) for a, z, k, name in candidates(b, features_tag(b))
             if (k, name) in names]
    for j, (_, z, ident) in enumerate(nodes):
        limit = nodes[j+1][0] if j+1 < len(nodes) else len(b)
        try:
            opts = list(candidates2(b, z, limit, code))
            if len(opts) != 1:
                continue
            sec = clock(b, opts[0][3]+46)
            if 700_000_000 <= sec <= 2_000_000_000:
                seconds[ident].add(sec)
        except (AssertionError, IndexError, UnicodeError, ValueError, struct.error):
            continue
    return seconds


def naming(b, a):
    if a+NAMING.size > len(b):
        return
    tag, context, feature_tag, document, ident, sec = NAMING.unpack_from(b, a)
    if short(tag) and context == 0 and short(feature_tag) and document < 0x7fff:
        return feature_tag, document, ident, sec


def main(root, maps, dest):
    rows = []
    by_code = defaultdict(Counter)
    lengths = Counter()
    for f in inputs(root, maps):
        d, code = f['sha'], f['version']
        c = by_code[code]
        streams = {s['type']: s for s in f['streams']}
        keys = streams.get('KeyWords', streams.get('KeyWords__ZLB'))
        names = {(int(x.get('id')), x.get('Name')) for x in xml(keys)
                 if x.get('id') and x.get('Name')}
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b, i = s['data'], s['id']
            seconds = indexed_seconds(b, code, names)
            for hit in re.finditer(re.escape(KEY), b):
                h = hit.start()-20
                if h < 2 or h+38 > len(b):
                    continue
                one, zero, kind = struct.unpack_from('<III', b, h)
                if (one, zero) not in ((1, 0), (0xffffffff, 0xffffffff)):
                    continue
                if not 1 <= kind <= 4096 or u16(b, h+36):
                    continue
                c['prefixes'] += 1
                z = h+38
                matches = []
                while (record := naming(b, z)) is not None:
                    _, document, ident, sec = record
                    c['rowsWithShape'] += 1
                    c['rowsWithKnownId'] += ident in seconds
                    pool = seconds.get(ident, ())
                    c['timePlusOne'] += sec+1 in pool
                    c['timeMinusOne'] += sec-1 in pool
                    c['timePlus25'] += sec+25 in pool
                    c['timeMinus25'] += sec-25 in pool
                    c['idPlusOne'] += sec in seconds.get(ident+1, ())
                    c['idMinusOne'] += sec in seconds.get(ident-1, ())
                    for shift in (-2, 2):
                        q = naming(b, z+shift)
                        c[f'rowShift{shift}'] += q is not None and q[-1] in seconds.get(q[-2], ())
                    if sec in pool:
                        matches.append([z, ident])
                        c['exactIdAndSecond'] += 1
                        c['exactIdAndSecondSlot255'] += document == 255
                        c['exactIdAndSecondOtherSlot'] += document != 255
                    z += 20
                if matches:
                    c['prefixesWithMatch'] += 1
                    c['prefixesWithOnlyMatchedRows'] += len(matches)*20 == z-(h+38)
                    lengths[(z-(h+38))//20, len(matches)] += 1
                    rows.append([d, i, code, h, kind, matches])
    total = Counter()
    for c in by_code.values():
        total.update(c)
    body = json.dumps(sorted(rows), separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(body, mtime=0))
    print(json.dumps(dict(counts=total, byCode=by_code,
                          lengths=[[*k, n] for k, n in sorted(lengths.items())],
                          rangesSHA256=hashlib.sha256(body).hexdigest()),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
