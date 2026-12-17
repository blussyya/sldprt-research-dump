"""EXP-495. Read alternate handle forms under the checked external-document tag."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import re
import struct
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (183, 188, 330)]
from arrays import inputs
from external_document_spans import EXTERNAL, read
from references import tag

PART = re.compile(r'\.(?:sldprt|sldasm|slddrw)$', re.I)


def basename(s):
    return PART.sub('', s.replace('\\', '/').split('/')[-1]).casefold()


def joined(b, start, code, k):
    try:
        handles, text, body, inline, config, z, cfg = read(b, start+2, code)
        roles = [tag(b, item[0], len(b))[1] for item in handles]
    except (AssertionError, ValueError, IndexError, struct.error, UnicodeError):
        return None
    for _, _, family, value in roles:
        if family == 'class' and value == k:
            continue
        if family != 'reference' or not 0 < value < 32767:
            return None
    if any(len(t) > 8000 or not all(x.isprintable() for x in t) for t in (*text, cfg)):
        return None
    return handles, text, body, inline, config, z, roles


def main(root, maps):
    total = Counter()
    by_code = defaultdict(Counter)
    by_stream = defaultdict(Counter)
    rows = []
    for f in inputs(root, maps):
        d, code = f['sha'][:8], f['version']
        total['files'] += 1
        for s in f['streams']:
            kind = s['type']
            if kind not in ('Config-N','Config-N-ResolvedFeatures'):
                continue
            b, i = s['data'], s['id']
            if EXTERNAL not in b or code < 4400:
                continue
            g = by_code[code]
            local = {}
            for m in re.finditer(re.escape(EXTERNAL), b):
                a, p = m.span()
                try:
                    handles, _, body0, _, _, z0, _ = read(b, p, code)
                    seq = [tag(b, item[0], len(b))[1] for item in handles]
                except (AssertionError, ValueError, IndexError, UnicodeError, struct.error):
                    continue
                if [r[2] for r in seq] != ['declaration', 'class'] or seq[0][3] != 'moCStringHandle_c':
                    continue
                k = seq[1][3]
                if not 3 <= k <= 32761:
                    continue
                ext, path, name = 0x8000 | (k-2), k+1, k+2
                g['declarationWitnesses'] += 1
                for off in (-1, 0, 1):
                    key = re.compile(re.escape(struct.pack('<H', ext+off)))
                    for t in key.finditer(b, z0):
                        u = t.start()
                        result = joined(b, u, code, k)
                        if not result:
                            continue
                        handles, text, h, inline, conf, z, roles = result
                        left, right = (r[3] for r in roles)
                        route = tuple(r[2] for r in roles)
                        predicted = route == ('reference','reference') and (left,right) == (path,name)
                        if off:
                            g['shiftedClassBodies'] += 1
                            g['shiftedClassTwoInline'] += route == ('class','class')
                            continue
                        if predicted:
                            g['previousVerifiedBodies'] += 1
                            continue
                        assert u not in local
                        g['additionalBodies'] += 1
                        g['bytes'] += z-u
                        g['-'.join(route)] += 1
                        same_word = b[h+3:h+7] == b[body0+3:body0+7]
                        g['sameHeadingWord'] += same_word
                        g['sameHeadingWordWithTwoReferences'] += same_word and route == ('reference','reference')
                        if len(text) == 2 and PART.search(text[0]):
                            g['twoInlineWithPartSuffix'] += 1
                            g['twoInlineWithSameBasename'] += basename(text[0]) == basename(text[1])
                        g['twoShortReferencesConsecutive'] += route == ('reference','reference') and right == left+1
                        g['twoShortReferencesDifferentByThree'] += route == ('reference','reference') and (left,right) == (path+3,name+3)
                        by_stream[kind]['records'] += 1
                        by_stream[kind]['bytes'] += z-u
                        local[u] = [d, i, code, kind, [a, z0], u, z, h, handles, inline,
                                    conf, route, [left, right], same_word]
            prev = 0
            for u,v in sorted(local.items()):
                assert u >= prev
                prev = v[6]
                rows.append(v)
            g['streamsWithAdditionalRecords'] += bool(local)
    for stats in by_code.values():
        total.update(stats)
    print(json.dumps(dict(totals=total, byCode=by_code, streams=by_stream,
                          ranges=sorted(rows)), sort_keys=True, indent=2))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:3]))
