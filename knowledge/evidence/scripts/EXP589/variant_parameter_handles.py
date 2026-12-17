"""EXP-589. Read handle pairs outside the EXP-564 selector."""
import hashlib
import json
import lzma
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 195, 458, 564)]
from named_scalars import CONFIG, candidates, features_tag, generic, headers, inputs, keyword
from parameter_handle_bodies import ERROR, body, d, handle, pmi, suffix


def pair(b, start, stop):
    options = []
    for skip in (0, 4, 8):
        a = start+skip
        if a+70 > stop or skip and any(b[start:a]):
            continue
        val = d(b, a)
        if not math.isfinite(val) or val and not 1e-9 <= abs(val) <= 1e4:
            continue
        if b[a+8:a+11] != bytes(3):
            continue
        for width in (43, 44, 47, 48):
            p, z = a+width, a+width+24
            if z+6 > stop:
                continue
            first, second = handle(b, p), handle(b, p+12)
            if first is None or second is None or first[1] == second[1]:
                continue
            if z+12 <= stop and handle(b, z) is not None:
                continue
            words = struct.unpack_from('<6H', b, p-12)
            tail = struct.unpack_from('<3H', b, z)
            if words[-1] != 0 or words[-2] > 4 or any(not 1 <= u <= 4 for u in tail):
                continue
            options.append((a, p, z, words, tail, val, first, second))
    return options[0] if len(options) == 1 else None


def spans(start, a, p, z, tail):
    out = []
    if start < a:
        out.append([start, a, 'prefixZerosUnknown'])
    out.extend([[a, a+8, 'storedF64'], [a+8, a+11, 'threeZeroBytes'],
                [a+11, p-12, 'prefixFieldsUnknown'], [p-12, p, 'preHandleWordsUnknown']])
    for i in (p, p+12):
        out.extend([[i, i+2, 'handleClassTag'], [i+2, i+4, 'handleSlot'],
                    [i+4, i+8, 'handleMinusOne'], [i+8, i+12, 'handleZeroWord']])
    out.append([z, z+6, 'threeFooterWordsUnknown'])
    if tail:
        a0, b0, c0, d0 = tail
        if z+6 < a0:
            out.append([z+6, a0, 'tailBytesUnknown'])
        out.extend([[a0, b0, 'tailFirstClassTag'], [b0, c0, 'tailZeroWord'], [c0, d0, 'tailLastClassTag']])
    return out


def main(root, maps, target):
    codes = defaultdict(Counter)
    counts = Counter()
    layouts = defaultdict(Counter)
    out = []
    for f in inputs(root, maps):
        sha, code = f['sha'][:8], f['version']
        pool = {s['type']: s for s in f['streams']}
        keys = pool.get('KeyWords') or pool.get('KeyWords__ZLB')
        conf = pool.get('CMgrHdr2')
        if keys is None or conf is None:
            continue
        try:
            names, labels = keyword(keys)
            selected, = [r[4] for r in headers(conf['data'], 3400 if code==3800 else code)[0] if r[3]]
        except ERROR:
            continue
        ann = pmi(pool.get('PMISemanticDataDB'))
        for s in f['streams']:
            mat = CONFIG.fullmatch(s['name'])
            if mat is None:
                continue
            b, active = s['data'], int(mat[1]) == selected
            try:
                tag = features_tag(b)
            except ERROR:
                continue
            params = list(generic(b, tag, code))
            features = [(a, name) for a, _, key, name in candidates(b, tag) if (key, name) in names]
            scope, k = '', 0
            for j, (p, q, a, name, kind) in enumerate(params):
                c = Counter()
                c['headers'+kind] += 1
                limit = params[j+1][0] if j+1 < len(params) else len(b)
                strict = body(b, a, limit) if a+73 <= limit else None
                result = None
                if strict and kind == 'named':
                    x, at, z, _, value, entries = strict
                    if len(entries) == 2:
                        result = (x, at, z, struct.unpack_from('<6H', b, at-12),
                                  (1, 1, 1), value, *entries)
                        c['renamedWithEarlierSelector'] += 1
                elif strict is None:
                    result = pair(b, a, limit)
                    if result:
                        c['newPairOutsideEarlierSelector'] += 1
                if not result:
                    counts.update(c)
                    codes[code].update(c)
                    continue
                x, at, z, words, footer, value, first, second = result
                c['addedRows'] += 1
                c['addedRows'+kind] += 1
                c['sameHandleTag'] += first[0] == second[0]
                c['noTwoInEitherCandidateWord'] += words[1] != 2 and words[2] != 2
                c['threeButNoTwoInCandidateWords'] += (words[1] == 3 or words[2] == 3) and 2 not in words[1:3]
                c['differentFooter'] += footer != (1, 1, 1)
                tail = suffix(b, z+6, limit)
                c['boundedTails'] += tail is not None
                for sh in (-2, 2):
                    c[f'firstHandleAt{sh}'] += handle(b, at+sh) == first
                while k < len(features) and features[k][0] < p:
                    scope = features[k][1]
                    k += 1
                evidence = ann.get(name+'@'+scope, ()) if active else ()
                c['pmiCandidates'] += bool(evidence)
                c['pmiExact'] += any(val == value for val, _ in evidence)
                for sh in (-2, 2):
                    c[f'pmiAt{sh}'] += any(val == d(b, x+sh) for val, _ in evidence)
                layouts[kind][str((at-x, footer))] += 1
                out.append([sha, s['id'], spans(a, x, at, z, tail)])
                counts.update(c)
                codes[code].update(c)
    raw = json.dumps(sorted(out), separators=(',', ':')).encode()
    target.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(counts=counts, byCode=codes, layouts=layouts,
                          rangesSHA256=hashlib.sha256(raw).hexdigest()), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
