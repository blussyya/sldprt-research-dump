"""EXP-490. Place checked CAM metadata fields in the original byte atlas."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (200, 487)]
from extend import checked, merge, plan, read, write
from coverage import ATLAS_DELTAS, labelled_unknown


def annotations():
    result = defaultdict(list)
    source = BASE / 'EXP489/original.json.xz'
    rows = json.loads(lzma.decompress(source.read_bytes()))['ranges']
    for d, i, code, name, schema, declaration, p, z, strings, middle, parent, word, checks, tail in rows:
        out = result[d, i, None]

        def add(a, b, label):
            assert p <= a < b <= z or (label == 'declaration' and declaration == a and b == p)
            out.append((a, b, 'camObject.' + label, 489, ('outside',)))

        if declaration is not None:
            add(declaration, p, 'declaration')
        start = p
        if parent:
            add(p, p+2, 'subclassTag')
            start += 2
        add(start, start+4, 'baseClassTags')
        add(start+4, start+6, 'zero')
        assert start+6 == strings[0][0]
        last = start+6
        for (a,b),label in zip(strings[:4], ('firstCString', 'secondCString', 'firstDateCString', 'secondDateCString')):
            assert last == a
            add(a,b,label)
            last = b
        assert last == middle and middle+10 == strings[4][0]
        add(middle, middle+4, 'selectorUnknown')
        add(middle+4, middle+8, 'zero')
        add(middle+8, middle+10, 'wordUnknown')
        a,b = strings[4]
        add(a,b,'secondCStringCopy' if checks[0] else 'fifthCString')
        add(b,b+4,'zero')
        add(b+4,b+8,'minusOne')
        add(b+8,b+10,'zero')
        a,b = strings[5]
        assert a == strings[4][1]+10 and b == z
        add(a,b,'classNameCString' if checks[1] else 'sixthCString')
    return result


def main(out):
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
    wanted = annotations()
    delta = [{(d, i, j): rows for d, i, j, rows in checked(n, 'delta')}
             for n in ATLAS_DELTAS]
    old = json.loads((BASE/'EXP487/counts.json').read_text())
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
            assert kind == 'GSSLMachineWorks'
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
                          remainingResolvedFeatures=old['remainingResolvedFeatures'],
                          remainingCAMStream=1085779-new),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
