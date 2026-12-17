"""EXP-504. Place the displayed-dimension list after grouped sketch relations in the original byte atlas."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (200, 502)]
from extend import checked, merge, plan, read, write
from coverage import ATLAS_DELTAS, labelled_unknown


def annotations():
    result = defaultdict(list)
    source = BASE / 'EXP503/original.json.xz'
    for d, i, code, start, count, dimensions in json.loads(
            lzma.decompress(source.read_bytes()))['lists']:
        out=result[d,i,None]

        def add(p,q,label):
            assert start <= p <= q
            if p<q:
                out.append((p,q,'sketchDisplayList.'+label,503,('outside',)))

        add(start,start+10,'zeroTrailer')
        add(start+10,start+12,'outerClassTag')
        add(start+12,start+14,'listCount')
        assert count==len(dimensions) and dimensions[0][0]==start+14
        for idx,(a,p,name,nv,h0,h,k,child,ext,t,fav,end) in enumerate(dimensions):
            add(a,p,'dimensionClassTag')
            add(p,p+151,'settingsUnknown')
            add(p+151,p+155,'viewCount')
            add(p+155,p+155+4*nv,'viewIds')
            add(p+155+4*nv,h0,'settingsUnknown')
            add(h0,h,'extraSettingsUnknown')
            add(h,k,'handleClassTag')
            add(k,t[0],'handlePayloadUnknown')
            for s,z in zip(t,t[1:]):
                add(s,z,'unicodeCString')
            assert t[-1]+310==fav and fav+10==end
            add(t[-1],fav,'placementUnknown')
            add(fav,fav+2,'favouriteClassTag')
            add(fav+2,end,'favouriteSentinels')
            if idx+1<len(dimensions):
                add(end,dimensions[idx+1][0],'siblingFooterUnknown')
    return result


def main(out):
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
    wanted = annotations()
    delta = [{(d, i, j): rows for d, i, j, rows in checked(n, 'delta')}
             for n in ATLAS_DELTAS]
    old = json.loads((BASE/'EXP502/counts.json').read_text())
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
