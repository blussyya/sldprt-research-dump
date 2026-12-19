"""Refine feature-body words checked against configuration atoms and native states."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE = Path(__file__).resolve().parent.parent
PREFIX = 'featureReferencePrelude.'


def load(p):
    return json.loads(lzma.decompress(p.read_bytes()))


def checked_token_pairs(proof):
    result = {}
    for file, i, code, a, owner, _, entries in proof['rows']:
        ids = [set(w[-1] for w in walks if w[-1] is not None) for _, _, walks in entries]
        if len(ids) != 2 or any(len(v) != 1 for v in ids):
            continue
        assert code == 15000
        result[file, i, a] = (owner, [next(iter(v)) for v in ids])
    return result


def requests(source, proof, native):
    frames = {(r['file'][:8], r['stream'], r['at']): r for r in load(source)['rows']}
    typed = checked_token_pairs(load(proof))
    assert len(typed) == 9
    requested, witness = defaultdict(set), Counter()
    for q in load(native)['rows']:
        key = q['file'], q['stream'], q['at']
        row = frames.pop(key)
        a,p = row['at'],row['body']
        x,y = q['atoms']
        z = q['third']
        owner = q['feature']
        assert (x,y,z) == tuple(row['bodyWords']) and owner == row['owner']
        assert not any(q['wrong']) and not q['modifiers'][1]
        ar = requested[key[0],key[1],None]

        def mark(begin, count, new, old):
            ar.add((begin,begin+count,PREFIX+new,1229,(PREFIX+old,)))

        if q['modifiers'][0]:
            mark(p+4,4,'currentFeatureResultAtomId','bodyFirstWordUnknown')
            witness['currentFeatureResult']+=1

        prior = q['modifiers'][0] and any(g is not None and any(
            f[4] is not None and f[4] != owner for f in b) for _,g,_,b,_ in q['matching'])
        if prior:
            mark(p+29,4,'priorBodyAtomId','bodySecondWordUnknown')
            witness['priorBodyAtom']+=1
            if z==y:
                mark(p+33,4,'duplicatePriorBodyAtomId','bodyThirdWordUnknown')
                witness['duplicatePriorBodyAtom']+=1

        if key in typed:
            org, ids = typed.pop(key)
            assert org == owner and ids == [x,y] and y==z and prior
            assert list(map(len,row['lists'])) == [1,1] and p == a+24
            mark(a+12,2,'listAConfigurationAtomIndex','listASecondWordUnknown')
            mark(a+20,2,'listBConfigurationAtomIndex','listBSecondWordUnknown')
            witness['typedListPair']+=1

    assert not frames and not typed
    return {k:v for k,v in requested.items() if v}, witness


def main(source, proof, native, dest):
    wanted, witness = requests(source,proof,native)
    ledger = {(d,i): v for d,i,v in read(186,'ledger') if (d,i,None) in wanted}
    prior = [{(d,i,j): v for d,i,j,v in checked(n,'delta') if (d,i,j) in wanted}
             for n in ATLAS_DELTAS if n != 1229]
    counts = json.loads((BASE/'EXP1228'/'counts.json').read_text())
    refined, differences = Counter(), defaultdict(Counter)
    out = []
    for h, (_,_,_,_,streams) in read(186,'atlas').items():
        d=h[:8]
        for i,(kind,length,_) in enumerate(streams):
            key=d,i,None
            terms=wanted.pop(key,None)
            if not terms:
                continue
            assert kind=='Config-N-ResolvedFeatures'
            cur=ledger.pop((d,i))
            for layer in prior:
                if patch:=layer.pop(key,None):
                    cur=merge(cur,patch,length)
            changes=plan(cur,sorted(terms),differences)
            if changes:
                out.append([*key,changes])
            for a,z,name,_,old in changes:
                assert labelled_unknown(old) and not labelled_unknown(name)
                refined[name]+=z-a
    assert not wanted and not ledger and not any(prior)
    n=sum(refined.values())
    counts.update(newExtractedBytes=0,refinedExtractedBytes=n,explicitUnknownChange=-n,
                  byLabel={},refinedByLabel=refined,affectedStreams=len(out),conflicts=differences,
                  independentlyChecked=witness,deltaSHA256=write(dest,sorted(out)))
    counts['extractedExplicitUnknown']-=n
    print(json.dumps(counts,indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
