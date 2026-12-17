"""EXP-563. Map the framing between copied naming links."""
import hashlib
import json
import lzma
import sys
from collections import Counter, defaultdict
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(BASE/f'EXP{n}') for n in (200,561)]
from extend import checked, merge, plan, read, write
from coverage import ATLAS_DELTAS, labelled_unknown


def places(data):
    trees = defaultdict(set)
    gaps = defaultdict(set)
    for d,i,c,n,known,spans in data['trees']:
        for a,z,k in spans:
            trees[d,i,None].add((a,z,'copiedNamingFrame.'+k,562,('outside',)))
    for d,i,c,a,z,signed_pair in data['intervals']:
        marks = gaps[d,i,None]

        def add(p,q,label):
            assert a<=p<=q<=z
            if p<q:
                marks.add((p,q,'copiedNamingFrame.'+label,562,('outside',)))

        p = z-4
        if signed_pair:
            add(a,a+4,'leafWordUnknown')
            add(a+4,a+8,'leafMinusOne')
            add(a+8,a+12,'leafZero')
            add(a+12,p,'remainingWordGroupUnknown')
        else:
            add(a,p,'precedingWordsUnknown')
        add(p,p+2,'classTag')
        add(p+2,z,'contextUnknown')
    return trees,gaps


def main():
    out,source = map(Path,sys.argv[1:])
    raw = lzma.decompress(source.read_bytes())
    verified = json.loads((BASE/'EXP562'/'original-counts.json').read_text())
    assert hashlib.sha256(raw).hexdigest() == verified['rangesSHA256']
    trees,gaps = places(json.loads(raw))
    prior = json.loads((BASE/'EXP561'/'counts.json').read_text())
    ledger = {(d,i):spans for d,i,spans in read(186,'ledger')}
    deltas = [{(d,i,j):r for d,i,j,r in checked(n,'delta') if j is None} for n in ATLAS_DELTAS]
    patches = []
    stats = Counter()
    conflicts = defaultdict(Counter)
    kept = Counter()
    for digest,(_,_,_,_,streams) in read(186,'atlas').items():
        d = digest[:8]
        for i,(label,size,_) in enumerate(streams):
            key = (d,i,None)
            forest,frames = trees.pop(key,()),gaps.pop(key,())
            if not forest and not frames:
                continue
            assert label=='Config-N-ResolvedFeatures'
            rows = ledger[d,i]
            for layer in deltas:
                if patch:=layer.get(key):
                    rows = merge(rows,patch,size)
            first = plan(rows,forest,conflicts)
            next_rows = merge(rows,first,size) if first else rows
            follow = plan(next_rows,frames,conflicts)
            combined = sorted(first+follow)
            if combined:
                patches.append([*key,combined])
            kept['completeTrees'] += sum(z-a for a,z,*_ in first)
            kept['betweenLinks'] += sum(z-a for a,z,*_ in follow)
            for a,z,k,_,previous in combined:
                assert previous=='outside'
                stats[k] += z-a
    assert not trees and not gaps
    total = sum(stats.values())
    unknown = sum(n for k,n in stats.items() if labelled_unknown(k))
    remainder = Counter(prior['remainingBytes'])
    remainder['extracted'] -= total
    patches.sort(key=lambda q:q[:2])
    print(json.dumps(dict(deltaSHA256=write(out,patches), byLabel=stats, conflicts=conflicts,
                          newByReader=kept, newExtractedBytes=total, remainingBytes=remainder,
                          extractedExplicitUnknown=prior['extractedExplicitUnknown']+unknown,
                          expandedExplicitUnknown=prior['expandedExplicitUnknown'],
                          remainingResolvedFeatures=prior['remainingResolvedFeatures']-total),
                     sort_keys=True, indent=2))


if __name__=='__main__':
    main()
