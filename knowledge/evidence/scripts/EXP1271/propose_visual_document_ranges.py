"""Keep checked visual documents that fall in still-outside atlas ranges."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys


def load(p):
    if p.suffix == '.xz':
        return json.loads(lzma.decompress(p.read_bytes()))
    return json.loads(p.read_bytes())


def intervals(frame):
    if any(not r['sameConfig'] for r in frame['rows']):
        return
    start, face = frame['start'], frame['face']
    yield (start, start+18, 'componentPrefixUnknown')
    yield (start+18, start+20, 'unitComponentClass')
    yield (start+20, face, 'unitComponentFieldsUnknown')
    yield (face, face+2, 'faceReferenceClass')
    yield (face+2, face+40, 'faceReferenceFieldsUnknown')
    for r in frame['rows']:
        a = r['at']
        yield (a, a+2, 'simpleSurfaceClass')
        yield (a+2, a+4, 'surfaceNullContext')
        yield (a+4, a+6, 'featureReferenceClass')
        yield (a+6, a+8, 'externalDocumentClass')
        yield (a+8, a+12, 'reusedDocumentStringHandles')
        yield (a+12, a+19, 'documentHeaderUnknown')
        for p, q in r['spans']:
            yield (p, q, 'inlineCStringUnknown')
        p, q, i, w = (r[k] for k in ('configAt', 'configEnd', 'idAt', 'wordAt'))
        yield (r['spans'][-1][1], p, 'beforeConfigurationUnknown')
        yield (p, q, 'configurationName')
        yield (q, i, 'afterConfigurationUnknown')
        yield (i, i+4, 'featureId')
        yield (i+4, w, 'featureSavedSecond')
        yield (w, r['end'], 'selectorUnknown')


def spans_outside(a, z, former):
    p = a
    for s, t in former:
        if t <= p:
            continue
        if s >= z:
            break
        if p < s:
            yield p, s
        p = max(p, t)
    if p < z:
        yield p, z


def main(report, atlas, former, out):
    historic = defaultdict(set)
    for h, i, _, _, _, spans in load(former)['rows']:
        for a, z, _ in spans:
            historic[h, i].add((a, z))
    outside = defaultdict(list)
    for h, code, i, kind, a, z, *_ in load(atlas)['rows']:
        if kind == 'VisualStates':
            outside[h, i].append((a, z))
    rows, labels, parts = [], Counter(), Counter()
    streams = set()
    for r in load(report)['rows']:
        if r['expanded'] is not None:
            continue
        h, i, c = r['file'], r['stream'], r['code']
        key = h, i
        before = sorted(historic[key])
        found = list(intervals(r))
        if not found:
            continue
        assert found[0][0] == r['start'] and found[-1][1] == r['end']
        assert all(a<z and (j==0 or found[j-1][1]==a) for j,(a,z,_) in enumerate(found))
        for ga, gz in outside[key]:
            spans = []
            for a, z, label in found:
                for p, q in spans_outside(max(ga, a), min(gz, z), before):
                    k = 'visualFaceDocument.' + label
                    spans.append([p, q, k])
                    labels[k] += q-p
                    parts[(h,i,ga,gz)] += q-p
            if spans:
                streams.add(key)
                rows.append([h,i,c,ga,gz,spans])
    rows.sort(key=lambda r: (r[0],r[1],r[5][0][0]))
    out.write_text(json.dumps(dict(labels=labels,rows=rows),sort_keys=True,separators=(',',':'))+'\n')
    print(json.dumps(dict(located=sum(labels.values()),
          explicitUnknown=sum(v for k,v in labels.items() if k.endswith('Unknown')),
          labels=labels,streams=len(streams),gaps=len(parts),
          byGap=[[h,i,a,z,v] for (h,i,a,z),v in sorted(parts.items())]),sort_keys=True))


if __name__ == '__main__':
    main(*map(Path, sys.argv[1:]))
