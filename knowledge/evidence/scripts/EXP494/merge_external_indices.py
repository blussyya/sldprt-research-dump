"""EXP-494. Place external object tags and resolved handle references in the atlas."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (200, 490)]
from extend import checked, merge, plan, read, write
from coverage import ATLAS_DELTAS, labelled_unknown

PREVIOUS = tuple('copiedExternalDocument.' + x for x in (
    'configurationString', 'copiedPrefix', 'firstHandleReference', 'flag',
    'secondHandleReference', 'shortClassTag', 'stampWordUnknown', 'zeroWordUnknown'))


def annotations():
    result = defaultdict(list)
    source = BASE/'EXP493/original.json.xz'
    for d, i, code, stream, a, z, h, strings, conf, declaration, end, tags, comparisons in json.loads(
            lzma.decompress(source.read_bytes()))['ranges']:
        out = result[d, i, None]

        def add(p, q, label):
            assert a <= p < q <= z
            out.append((p, q, 'indexedExternalDocument.'+label, 493, ('outside', *PREVIOUS)))

        assert h == a+6
        add(a, a+2, 'shortClassTag')
        add(a+2, a+4, 'pathHandleReference')
        add(a+4, h, 'nameHandleReference')
        add(h, h+1, 'flag')
        add(h+1, h+3, 'zero')
        add(h+3, h+7, 'headerWordUnknown')
        p = h+7
        for x, y in strings:
            assert p == x
            add(x, y, 'inlineCString')
            p = y
        add(p, conf, 'preConfigurationFieldsUnknown')
        add(conf, z, 'configurationCString')
    return result


def main(out):
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
    wanted = annotations()
    delta = [{(d, i, j): rows for d, i, j, rows in checked(n, 'delta')}
             for n in ATLAS_DELTAS]
    old = json.loads((BASE/'EXP490/counts.json').read_text())
    left = Counter(old['remainingBytes'])
    unknown = old['extractedExplicitUnknown']
    added, refined, streams = Counter(), Counter(), Counter()
    skipped = defaultdict(Counter)
    edits = []
    for d, (_, _, _, _, archive_streams) in read(186, 'atlas').items():
        for i, (kind, n, _) in enumerate(archive_streams):
            key = (d[:8], i, None)
            requests = wanted.pop(key, [])
            if not requests:
                continue
            assert kind in ('Config-N', 'Config-N-ResolvedFeatures')
            prior = ledger[d[:8], i]
            for change in delta:
                patch = change.get(key)
                if patch:
                    prior = merge(prior, patch, n)
            edit = plan(prior, requests, skipped)
            if not edit:
                continue
            edits.append([*key, edit])
            for p, q, label, _, previous in edit:
                size = q-p
                if previous == 'outside':
                    added[label] += size
                    streams[kind] += size
                    left['extracted'] -= size
                else:
                    assert previous in PREVIOUS
                    refined[previous] += size
                unknown += size*(labelled_unknown(label)-labelled_unknown(previous))
    assert not wanted
    edits.sort(key=lambda row: (row[0], row[1]))
    print(json.dumps(dict(deltaSHA256=write(out, edits), newExtractedBytes=sum(added.values()),
                          addedByLabel=added, newByStream=streams, refinedPriorBytes=refined,
                          conflicts=skipped, remainingBytes=left, extractedExplicitUnknown=unknown,
                          remainingResolvedFeatures=old['remainingResolvedFeatures']-streams['Config-N-ResolvedFeatures']),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
