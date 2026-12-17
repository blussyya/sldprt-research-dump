"""EXP-552. Add dimension settings and cut-list tables to the part atlas."""
import hashlib
import json
import lzma
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (200,549)]
from extend import checked, merge, plan, read, write
from coverage import ATLAS_DELTAS, labelled_unknown


def main():
    out, style_source, cut_source = map(Path, sys.argv[1:])
    wanted = defaultdict(set)
    kinds = defaultdict(set)
    for n, prefix, source, allowed in (
        (550,'dimensionStyleTail',style_source,('Config-N',)),
        (551,'cutListProperty',cut_source,('Config-N','Config-N-ResolvedFeatures')),
    ):
        raw = lzma.decompress(source.read_bytes())
        verified = json.loads((BASE/f'EXP{n}'/'original-counts.json').read_text())
        assert hashlib.sha256(raw).hexdigest() == verified['rangesSHA256']
        for d,i,ranges in json.loads(raw):
            key = (d,i,None)
            kinds[key].update(allowed)
            for a,z,label in ranges:
                wanted[key].add((a,z,prefix+'.'+label,n,('outside',)))
    ledger = {(d,i):rows for d,i,rows in read(186,'ledger')}
    deltas = [{(d,i,j):r for d,i,j,r in checked(n,'delta') if j is None} for n in ATLAS_DELTAS]
    prior = json.loads((BASE/'EXP549'/'counts.json').read_text())
    left = Counter(prior['remainingBytes'])
    rf = prior['remainingResolvedFeatures']
    unknown = prior['extractedExplicitUnknown']
    added, added_family, conflicts, edits = Counter(), Counter(), defaultdict(Counter), []
    for full, (_,_,_,_,streams) in read(186,'atlas').items():
        d = full[:8]
        for i,(kind,size,_) in enumerate(streams):
            key = (d,i,None)
            settings = wanted.pop(key, ())
            if not settings:
                continue
            assert kind in kinds.pop(key)
            rows = ledger[d,i]
            for delta in deltas:
                if patch := delta.get(key):
                    rows = merge(rows,patch,size)
            clip = plan(rows,settings,conflicts)
            if clip:
                edits.append([*key,clip])
            for a,z,label,_,previous in clip:
                assert previous == 'outside'
                b = z-a
                left['extracted'] -= b
                rf -= b*(kind == 'Config-N-ResolvedFeatures')
                added[label] += b
                added_family[kind] += b
                unknown += b*labelled_unknown(label)
    assert not wanted and not kinds
    edits.sort(key=lambda x:x[:2])
    print(json.dumps(dict(deltaSHA256=write(out,edits), byLabel=added,
                          newByFamily=added_family, conflicts=conflicts,
                          newExtractedBytes=sum(added.values()), remainingBytes=left,
                          extractedExplicitUnknown=unknown,
                          expandedExplicitUnknown=prior['expandedExplicitUnknown'],
                          remainingResolvedFeatures=rf), sort_keys=True, indent=2))


if __name__ == '__main__':
    main()
