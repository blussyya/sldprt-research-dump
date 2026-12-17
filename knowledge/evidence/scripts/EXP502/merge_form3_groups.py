"""EXP-502. Place counted form-3 sketch relation lists in the original byte atlas."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (200, 500)]
from extend import checked, merge, plan, read, write
from coverage import ATLAS_DELTAS, labelled_unknown


def annotations():
    result = defaultdict(list)
    source = BASE / 'EXP501/original.json.xz'
    for d, i, code, start, stop, groups, owner, comparisons in json.loads(
            lzma.decompress(source.read_bytes()))['ranges']:
        out = result[d, i, None]

        def add(x, y, label):
            assert start <= x <= y <= stop
            if x < y:
                out.append((x, y, 'form3RelationGroup.' + label, 501, ('outside',)))

        p = start
        for rows in groups:
            add(p, p+2, 'count')
            p += 2
            for a, z, kind, offset, handles, special in rows:
                assert a == p
                type_at = a+offset
                q = type_at+(16 if offset==26 else 14)
                add(a, a+8, 'prefixUnknown')
                add(a+8, a+12, 'minusOne')
                add(a+12, type_at, 'beforeTypeUnknown')
                add(type_at, type_at+4, 'type')
                add(type_at+4, type_at+6, 'form')
                add(type_at+6, q, 'formFlagsUnknown')
                for tag, slot, name in handles:
                    h = q+(6+len(name) if tag == 0xffff else 2)
                    add(q, h, 'handleTag')
                    add(h, h+2, 'handleSlot')
                    add(h+2, h+6, 'minusOne')
                    q = h+6
                    if code >= 7000:
                        add(q, q+4, 'zero')
                        q += 4
                if special:
                    assert q+40 == z
                    add(q, q+8, 'zeroAfterHandles')
                    add(q+8, q+16, 'twoMinusOneWords')
                    q += 16
                add(q, z, 'rowTailUnknown')
                p = z
        assert p == stop
    return result


def main(out):
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
    wanted = annotations()
    delta = [{(d, i, j): rows for d, i, j, rows in checked(n, 'delta')}
             for n in ATLAS_DELTAS]
    old = json.loads((BASE/'EXP500/counts.json').read_text())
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
