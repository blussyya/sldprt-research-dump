"""EXP-506. Add display-list ends and split checked footer fields in the original byte atlas."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

BASE = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(BASE / f'EXP{n}') for n in (200, 504)]
from extend import checked, merge, plan, read, write
from coverage import ATLAS_DELTAS, labelled_unknown


def annotations():
    result = defaultdict(list)
    source = BASE/'EXP505/original.json.xz'
    for d,i,code,relation_end,sketch_start,region,nreg,spans in json.loads(
            lzma.decompress(source.read_bytes()))['lists']:
        out=result[d,i,None]

        def add(p,q,label,prior=('outside',)):
            assert relation_end<=p<=q
            if p<q:
                out.append((p,q,'sketchDisplayFooter.'+label,505,prior))

        sibling=('outside','sketchDisplayList.siblingFooterUnknown')
        header=('outside','sketchDisplayList.extraSettingsUnknown','sketchDisplayList.settingsUnknown',
                'displayDimension.settingsTailUnknown')
        for ext,a,z,positions,direction in spans:
            if ext is not None:
                add(ext,ext+8,'oneF64',header)
                add(ext+8,ext+16,'zeroAndOneU32',header)
            confirmed=[(a+70,a+142,'identityMatrix'),
                       *((a+x,a+x+4,'emptyCString') for x in positions),
                       *(direction or ())]
            q=a
            for p,e,label in sorted(confirmed,key=lambda row: row[0]):
                assert q<=p<e<=z
                add(q,p,'footerUnknown')
                add(p,e,label,sibling if 'Unknown' not in label else ('outside',))
                q=e
            add(q,z,'footerUnknown')
        assert spans[-1][2]==sketch_start and region==sketch_start+170
        p=sketch_start
        add(p,p+4,'leadingZeroWord')
        add(p+4,p+12,'preSignatureUnknown')
        add(p+12,p+16,'twoThenOneU16')
        add(p+16,p+88,'beforeCStringUnknown')
        add(p+88,p+92,'emptyCString')
        add(p+92,region,'betweenCStringAndRegionsUnknown')
        add(region,region+2,'regionTag' if nreg is not None else 'regionNullTag')
        if nreg is not None:
            add(region+2,region+4,'regionCount')
    return result


def main(out):
    ledger = {(d, i): rows for d, i, rows in read(186, 'ledger')}
    wanted = annotations()
    delta = [{(d, i, j): rows for d, i, j, rows in checked(n, 'delta')}
             for n in ATLAS_DELTAS]
    old = json.loads((BASE/'EXP504/counts.json').read_text())
    left = Counter(old['remainingBytes'])
    unknown = old['extractedExplicitUnknown']
    added, refined, skipped = Counter(), Counter(), defaultdict(Counter)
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
                if previous=='outside':
                    added[label]+=q-p
                    left['extracted']-=q-p
                else:
                    refined[previous]+=q-p
                    if labelled_unknown(previous):
                        unknown-=q-p
                if labelled_unknown(label):
                    unknown+=q-p
    assert not wanted
    edits.sort(key=lambda row: (row[0], row[1]))
    new = sum(added.values())
    print(json.dumps(dict(deltaSHA256=write(out, edits), newExtractedBytes=new,
                          addedByLabel=added, refinedUnknownByOldLabel=refined, conflicts=skipped, remainingBytes=left,
                          extractedExplicitUnknown=unknown,
                          remainingResolvedFeatures=old['remainingResolvedFeatures']-new),
                     indent=2, sort_keys=True))


if __name__ == '__main__':
    main(Path(sys.argv[1]))
