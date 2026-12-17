"""EXP-500. Place newly indexed sketch-region fields in the original byte atlas."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (200, 498)]
from extend import checked, merge, plan, read, write
from coverage import ATLAS_DELTAS, labelled_unknown


def annotations():
    result = defaultdict(list)
    source = BASE / 'EXP499/original.json.xz'
    rows = json.loads(lzma.decompress(source.read_bytes()))['tables']
    for d, i, code, a, z, regions, mode, suffix in rows:
        out = result[d, i, None]

        def add(x, y, label, limit=z):
            assert a <= x < y <= limit
            out.append((x, y, 'sketchRegion.' + label, 499, ('outside',)))

        add(a, a+2, 'outerListTag')
        add(a+2, a+4, 'regionCount')
        last = a+4
        for p, k, end, handles in regions:
            assert last == p
            add(p, k, 'regionDeclaration' if p+2 != k else 'regionTag')
            add(k, k+2, 'handleListTag')
            add(k+2, k+4, 'handleCount')
            last = k+4
            for h, stop, tag, slot in handles:
                assert h == last
                if slot is None:
                    assert tag == 0 and stop == h+2
                    add(h, stop, 'nullHandle')
                else:
                    q = stop - (10 if code >= 7000 else 6)
                    add(h, q, 'handleClassTag')
                    add(q, q+2, 'handleSlot')
                    add(q+2, q+6, 'minusOne')
                    if code >= 7000:
                        add(q+6, stop, 'zero')
                last = stop
            assert last == end
        assert last == z
        if suffix:
            width, end = suffix
            add(z, z+width, 'zeroBeforeChainCounts', end)
            add(z+width, z+width+4, 'chainCount', end)
            add(z+width+4, z+width+8, 'chainCountCopy', end)
    return result


def main(out):
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
    wanted = annotations()
    delta = [{(d, i, j): rows for d, i, j, rows in checked(n, 'delta')}
             for n in ATLAS_DELTAS]
    old = json.loads((BASE/'EXP498/counts.json').read_text())
    left = Counter(old['remainingBytes'])
    unknown = old['extractedExplicitUnknown']
    added, skipped = Counter(), defaultdict(Counter)
    edits = []
    for d, (_, _, _, _, streams) in read(186, 'atlas').items():
        for i, (kind, n, _) in enumerate(streams):
            key = (d[:8], i, None)
            proposals = wanted.pop(key, [])
            if not proposals:
                continue
            assert kind == 'Config-N-ResolvedFeatures'
            prior = ledger[d[:8], i]
            for change in delta:
                prior = merge(prior, change.get(key, []), n)
            edit = plan(prior, proposals, skipped)
            if not edit:
                continue
            edits.append([*key, edit])
            for p, q, label, _, previous in edit:
                assert previous == 'outside'
                added[label] += q-p
                left['extracted'] -= q-p
                if labelled_unknown(label):
                    unknown += q-p
    assert not wanted
    edits.sort(key=lambda row: (row[0], row[1]))
    new = sum(added.values())
    print(json.dumps(dict(deltaSHA256=write(out, edits), newExtractedBytes=new,
                          addedByLabel=added, conflicts=skipped, remainingBytes=left,
                          extractedExplicitUnknown=unknown,
                          remainingResolvedFeatures=old['remainingResolvedFeatures']-new),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
