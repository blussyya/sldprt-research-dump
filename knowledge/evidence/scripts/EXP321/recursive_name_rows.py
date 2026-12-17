"""EXP-321. Read the nested naming rows of the 0739c559 witness."""
import gzip
import hashlib
import json
import re
import struct
import sys
from collections import Counter
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (203, 204, 266, 268)]
from feature_nodes import inputs, xml
from short_reference_prefixes import KEY, short, u16
from topology_naming_rows import naming

HEADER = struct.Struct('<4HII')
ROOT, SHORT, LONG = 0x83f2, 0x83f7, 0x8405
LINK, DOCUMENT = 0x83f4, 1014


def walk(b, p, depth, stream_ids, anchors, rows, stats):
    if depth > 3 or p + HEADER.size > len(b):
        raise ValueError('depth or length')
    tag, context, link, slot, feature, second = HEADER.unpack_from(b, p)
    if link != LINK or slot != DOCUMENT or not 700_000_000 <= second <= 2_000_000_000:
        raise ValueError('link')
    if depth and context:
        raise ValueError('child context')
    stats['nodeCount'] += 1
    stats['nodeIndexedInKeyWords'] += feature in stream_ids
    stats['nodeExactTopologyAnchor'] += (feature, second) in anchors
    body = p + HEADER.size
    child = None
    ordinal = None
    if tag == ROOT:
        child = body
        z, _ = walk(b, child, depth + 1, stream_ids, anchors, rows, stats)
        ordinal = struct.unpack_from('<I', b, z)[0]
        end = z + 4
        stats['nestedNode' if depth else 'topNode'] += 1
    elif tag == SHORT:
        value = struct.unpack_from('<I', b, body)[0]
        if not 1 <= value <= 10:
            raise ValueError('short leaf value')
        end = body + 4
        stats['shortLeaves'] += 1
    elif tag == LONG:
        kind, m1, zero = struct.unpack_from('<3I', b, body)
        if kind not in (3, 7) or m1 != 0xffffffff or zero != 0:
            raise ValueError('long leaf suffix')
        end = body + 12
        stats['longLeaves'] += 1
    else:
        raise ValueError('unidentified node class')
    rows.append([p, body, end, depth, tag, feature, child, ordinal])
    return end, ordinal


def check(b, at, stream_ids, anchors):
    if at < 0 or at + 24 > len(b):
        return None
    n = struct.unpack_from('<I', b, at)[0]
    if not 4 <= n <= 10000:
        return None
    ctx = u16(b, at + 6)
    if not 0 < ctx < 0x7fff:
        return None
    stats, widths, out = Counter(), Counter(), []
    pos = at + 4
    try:
        root_pointer = b[pos:pos + 16]
        for wanted in range(1, n + 1):
            if b[pos:pos + 16] != root_pointer or u16(b, pos) != ROOT:
                return None
            q, ordinal = walk(b, pos, 0, stream_ids, anchors, out, stats)
            if ordinal != wanted:
                return None
            widths[q - pos] += 1
            pos = q
        if u16(b, pos) != n or not short(u16(b, pos + 2)):
            return None
    except (ValueError, IndexError, struct.error):
        return None
    return pos, widths, sorted(out), stats


def main(root, maps, dest):
    saved = []
    for f in inputs(root, maps):
        d = f['sha']
        if not d.startswith('0739c559'):
            continue
        ss = {s['type']: s for s in f['streams']}
        keys = ss.get('KeyWords', ss.get('KeyWords__ZLB'))
        stream_ids = {int(x.get('id')) for x in xml(keys) if x.get('id')}
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b = s['data']
            anchors = set()
            for hit in re.finditer(re.escape(KEY), b):
                h = hit.start() - 20
                if h < 2 or h + 38 > len(b) or u16(b, h + 36):
                    continue
                a, v, kind = struct.unpack_from('<3I', b, h)
                if (a, v) not in ((1, 0), (0xffffffff, 0xffffffff)) or not 1 <= kind <= 4096:
                    continue
                p = h + 38
                while (r := naming(b, p)) is not None:
                    p += 20
                    tag, context, feature, second = r
                    if (tag, context) == (LINK, DOCUMENT) and feature in stream_ids:
                        anchors.add((feature, second))
            for hit in re.finditer(re.escape(struct.pack('<H', ROOT)), b):
                at = hit.start() - 4
                v = check(b, at, stream_ids, anchors)
                if v is not None:
                    end, widths, rows, stats = v
                    stats['shiftedStart'] = sum(check(b, at + off, stream_ids, anchors) is not None
                                                for off in (-2, 2))
                    saved.append([d, s['id'], f['version'], at, end, widths, stats, rows])
    raw = json.dumps(saved, separators=(',', ':')).encode()
    dest.write_bytes(gzip.compress(raw, mtime=0))
    print(json.dumps(dict(lists=[r[:-1] for r in saved],
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
