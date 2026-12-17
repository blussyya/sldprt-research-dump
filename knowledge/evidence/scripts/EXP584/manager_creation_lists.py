"""EXP-584. Check the CMgr creation list against the feature archive."""
import hashlib
import json
import lzma
import re
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 191, 203, 204, 330)]
from arrays import u16, u32
from child_lists import candidates2
from external_document_spans import declaration
from feature_nodes import candidates, clock, features_tag, inputs, xml

LIST = re.compile(re.escape(declaration('suObList')))
RECORD = struct.Struct('<III')
ERRORS = (AssertionError, IndexError, KeyError, UnicodeError, ValueError, struct.error)


def refs(b, code, names, found):
    nodes = [(a, z, k) for a, z, k, name in candidates(b, features_tag(b))
             if (k, name) in names]
    for j, (_, z, key) in enumerate(nodes):
        limit = nodes[j+1][0] if j+1 < len(nodes) else len(b)
        try:
            options = list(candidates2(b, z, limit, code))
            if len(options) != 1:
                continue
            p = options[0][3]+46
            seconds = clock(b, p)
            if 700_000_000 <= seconds <= 2_000_000_000:
                found[key].add((seconds, b[p:p+8]))
        except ERRORS:
            continue


def layout(b, p):
    if p+6 > len(b) or u16(b, p) != 0:
        return None
    n = u32(b, p+2)
    q, z = p+6, p+6+RECORD.size*n
    if n > 4096 or z > len(b):
        return None
    for a in range(q, z, RECORD.size):
        if u32(b, a) == 0 or not 800_000_000 < clock(b, a+4) < 2_000_000_000:
            return None
    return n, q, z


def main(root, maps, target):
    counts = Counter()
    codes = defaultdict(Counter)
    ranges = []
    for f in inputs(root, maps):
        sha, code = f['sha'][:8], f['version']
        streams = {s['type']: s for s in f['streams']}
        keys = streams.get('KeyWords', streams.get('KeyWords__ZLB'))
        names = {(int(x.get('id')), x.get('Name')) for x in xml(keys) if x.get('id') and x.get('Name')}
        known = {k for k, _ in names}
        saved = defaultdict(set)
        for s in f['streams']:
            if s['type'] == 'Config-N-ResolvedFeatures':
                try:
                    refs(s['data'], code, names, saved)
                except ERRORS:
                    counts['referenceArchiveReadFailures'] += 1
                    codes[code]['referenceArchiveReadFailures'] += 1
        for s in f['streams']:
            if s['type'] != 'CMgr':
                continue
            b = s['data']
            for m in LIST.finditer(b):
                a, p = m.span()
                c = Counter(declarations=1)
                result = layout(b, p)
                if result is None:
                    c['unreadDeclarations'] += 1
                    counts.update(c)
                    codes[code].update(c)
                    continue
                n, q, z = result
                c['tables'] += 1
                c['emptyTables'] += n == 0
                c['rows'] += n
                c['bytes'] += z-a
                fields = [[a, p, 'creationListClass'], [p, p+2, 'listWordUnknown'], [p+2, q, 'creationListCount']]
                for r in range(q, z, RECORD.size):
                    k, hi, lo = RECORD.unpack_from(b, r)
                    t = clock(b, r+4)
                    c['idsInKeywords'] += k in known
                    c['comparisonRows'] += bool(saved.get(k))
                    c['sameSecond'] += any(t == second for second, _ in saved.get(k, ()))
                    c['sameFiletimeBytes'] += (t, b[r+4:r+12]) in saved.get(k, ())
                    c['sameSwappedFiletimeBytes'] += (clock(b, r+4, True), struct.pack('<II', lo, hi)) in saved.get(k, ())
                    c['sameSecondNextId'] += any(t == second for second, _ in saved.get(k+1, ()))
                    for sh in (-2, 2):
                        at = r+sh
                        if 0 <= at and at+12 <= len(b):
                            c[f'knownAt{sh}'] += u32(b, at) in known and 800_000_000 < clock(b, at+4) < 2_000_000_000
                    fields.extend([[r, r+4, 'featureId'], [r+4, r+12, 'filetimeHighThenLow']])
                counts.update(c)
                codes[code].update(c)
                ranges.append([sha, s['id'], fields])
    raw = json.dumps(sorted(ranges), separators=(',', ':')).encode()
    target.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(counts=counts, byCode=codes, rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
