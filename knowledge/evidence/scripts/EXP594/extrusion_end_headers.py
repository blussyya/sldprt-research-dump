"""EXP-594. Read literal blind and mid-plane end-spec headers."""
import hashlib
import json
import lzma
import math
import re
import struct
import sys
from bisect import bisect_left
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 195, 203, 330, 458)]
from arrays import u16, u32
from external_document_spans import declaration
from feature_nodes import candidates, features_tag, inputs, xml
from named_scalars import generic

CLASS = declaration('moEndSpec_c')
LITERAL = re.compile(re.escape(CLASS))
FROM = re.compile(re.escape(declaration('moFromEndSpec_c')))
DISTANCE = declaration('moDisplayDistanceDim_c')
ERRORS = (AssertionError, IndexError, KeyError, UnicodeError, ValueError, struct.error)


def feature_header(b, p):
    if p+28 > len(b):
        return None
    flags = struct.unpack_from('<HHHHHIHII', b, p)
    a, side, c, d, e, f, g, cond, secondary = flags
    if (a, c, e, g) != (0, 0, 0, 0) or any(x not in (0, 1) for x in (side, d, f)):
        return None
    if cond not in (0, 6) or secondary != 0:
        return None
    slot = u16(b, p+24)
    if b.startswith(DISTANCE, p+24):
        return side, cond, 'literalDimension'
    if 0x8000 <= slot < 65535 and u16(b, p+26) == 0:
        return side, cond, 'shortDimension'
    return None


def main(root, maps, target):
    counts = Counter()
    codes = defaultdict(Counter)
    out = []
    for f in inputs(root, maps):
        sha, code = f['sha'][:8], f['version']
        streams = {s['type']: s for s in f['streams']}
        keywords = streams.get('KeyWords', streams.get('KeyWords__ZLB'))
        semantics = {(int(x.get('id')), x.get('Name')): x.tag for x in xml(keywords) if x.get('id') and x.get('Name')}
        for s in f['streams']:
            if s['type'] != 'Config-N-ResolvedFeatures':
                continue
            b = s['data']
            matches = list(LITERAL.finditer(b))
            if not matches:
                continue
            followers = [m.start() for m in FROM.finditer(b)]
            try:
                tag = features_tag(b)
                pars = list(generic(b, tag, code))
                named = [(a, semantics[k, n]) for a, _, k, n in candidates(b, tag) if (k, n) in semantics]
            except ERRORS:
                pars, named = [], []
            c = Counter(literalDeclarations=len(matches))
            for m in matches:
                a, p = m.span()
                got = feature_header(b, p)
                if got is None:
                    c['outsideLayout'] += 1
                    continue
                side, cond, kind = got
                j = bisect_left(followers, p+24)
                if j >= len(followers):
                    c['missingFromSpec'] += 1
                    continue
                q = followers[j]
                inside = [i for i in pars if p+24 < i[0] < q and i[-1] == 'D']
                if not 1 <= len(inside) <= 2 or q-p > 5000:
                    c['noOneOrTwoDepthNodes'] += 1
                    continue
                before = [v for x, v in named if x < a]
                c['validatedHeader'] += 1
                c['knownPreviousExtrusion'] += bool(before) and before[-1] == 'Extrusion'
                c['mode'+str(cond)] += 1
                c[kind] += 1
                c['oneDepthNode'] += len(inside) == 1
                c['twoDepthNodes'] += len(inside) == 2
                for sh in (-2, 2):
                    c[f'headerAt{sh}'] += feature_header(b, p+sh) == got
                fields = [[a, p, 'class'], [p, p+16, 'prefixWordsUnknown'], [p+16, p+20, 'primaryMode'],
                          [p+20, p+24, 'secondaryWordUnknown']]
                out.append([sha, s['id'], fields])
            counts.update(c)
            codes[code].update(c)
    raw = json.dumps(sorted(out), separators=(',', ':')).encode()
    target.write_bytes(lzma.compress(raw))
    print(json.dumps(dict(counts=counts, byCode=codes, rangesSHA256=hashlib.sha256(raw).hexdigest()),
                     sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
