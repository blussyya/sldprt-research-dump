"""EXP-498. Label XML-confirmed external document heading times in the atlas."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (200, 496)]
from extend import checked, merge, plan, read, write
from coverage import ATLAS_DELTAS, labelled_unknown

PREVIOUS = ('externalDocument.stampWordUnknown',
            'indexedExternalDocument.headerWordUnknown',
            'shortExternalDocument.headerWordUnknown',
            'nsriRow.marker', 'sketch.object',
            'configurationSketch.objectUnknown', 'recovered.externalUnknown')


def annotations():
    result = defaultdict(list)
    source = BASE/'EXP497/original.json.xz'
    for d, i, code, a, z, kind, mode in json.loads(lzma.decompress(source.read_bytes()))['matches']:
        assert z-a == 4
        result[d, i, None].append((a, z, 'externalDocument.featuresXmlCreationTime', 497, ('outside', *PREVIOUS)))
    return result


def main(out):
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
    wanted = annotations()
    delta = [{(d, i, j): rows for d, i, j, rows in checked(n, 'delta')}
             for n in ATLAS_DELTAS]
    old = json.loads((BASE/'EXP496/counts.json').read_text())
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
