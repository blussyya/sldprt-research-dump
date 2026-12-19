"""Intersect the checked Config-N view bridges with the current outside ranges."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys


def read(path):
    if path.suffix == '.xz':
        return json.loads(lzma.decompress(path.read_bytes()))
    return json.loads(path.read_bytes())


def candidate(row):
    d, i, code, v, end, k, q, predicted, m, ann, n, rows, manager = row
    yield end, k, 'modelViewBridge.fixedFieldsUnknown'
    yield k, q, 'featureColorTable.declaration'
    yield q, q+4, 'featureColorTable.appearanceCount'
    cursor = q+4
    for p, z, h, strings, compare in rows:
        assert p == cursor
        for a, stop, size in strings:
            if cursor < a:
                yield cursor, a, 'featureColorTable.appearanceFieldsUnknown'
            yield a, stop, 'featureColorTable.appearanceCString'
            cursor = stop
        yield cursor, z, 'featureColorTable.appearanceFieldsUnknown'
        cursor = z
    assert cursor == predicted-14
    yield cursor, predicted, 'featureColorTable.footerUnknown'
    yield predicted, m, 'sketchBlockManager.declaration'
    if manager is None:
        return
    kind, (p, q, a, n, list_form, after, trailer) = manager
    yield m, p, 'sketchBlockManager.bodyUnknown'
    label = 'annotationListDeclaration' if list_form == 'literal' else 'annotationListTag'
    yield p, q, 'sketchBlockManager.'+label
    yield q, a, 'sketchBlockManager.annotationCount'
    if n == 0:
        yield a, after, 'sketchBlockManager.emptyAnnotationTrailerUnknown'


def main(data, gaps, output):
    wanted = defaultdict(list)
    pairs = {('view.tailUnknown', 'annotationView.groupCount'),
             ('view.number', 'annotationView.groupCount')}
    S = Counter()
    for h,c,i,k,a,z,l,r,_ in read(gaps)['rows']:
        if k != 'Config-N' or (l,r) not in pairs:
            continue
        wanted[h, i].append((a, z, l, r))
        S['inputGapBytes'] += z-a
        S['inputGaps'] += 1
    stats = Counter()
    for_handoff = []
    retained = []
    for row in read(data)['rows']:
        d, i, code = row[:3]
        for a,z,l,r in wanted.pop((d,i), []):
            spans = []
            p0 = a
            for p, q, label in candidate(row):
                x, stop = max(a, p), min(q, z)
                if stop <= x:
                    continue
                assert x >= p0
                p0 = stop
                spans.append([x, stop, label])
                stats[label] += stop-x
            if spans:
                S['withProposals'] += 1
                S['fullyCovered'] += sum(y-x for x,y,_ in spans) == z-a
                for_handoff.append([d, i, code, a, z, spans])
            else:
                retained.append([d, i, code, a, z])
    assert not wanted
    S['mappedBytes'] = sum(stats.values())
    S['remainingBytes'] = S['inputGapBytes'] - S['mappedBytes']
    S['unknownBytes'] = sum(n for label, n in stats.items() if label.endswith('Unknown'))
    result = dict(totals=S, spanBytes=stats, rows=sorted(for_handoff), retained=sorted(retained))
    output.write_text(json.dumps(result, sort_keys=True, separators=(',', ':'))+'\n')


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
