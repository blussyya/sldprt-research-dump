"""Compare two size sources on identical body and count groups."""
from collections import Counter
import json
from pathlib import Path
import sys

FIELDS = ('bodyDiagonalMetres', 'unionDiagonalMetres', 'vertexDiagonalMetres')
EDGE = 1e-15


def peak(groups):
    starts = {x for ranges in groups for x,y in ranges}
    return max((sum(any(a <= x < b for a,b in q) for q in groups), x) for x in starts)


def sample_intervals(rows, a):
    return [(lo/a,hi/a) for lo,hi in rows]


def main(chord, native):
    data = json.loads(chord.read_text())['cases']
    box = {(x['h'],x['partition'],x['body']):x for x in json.loads(native.read_text())['rows']}
    proof = {}
    for label in FIELDS:
        samples = []
        for q in data:
            key = q['part'],q['partition'],q['body']
            same = box.get(key)
            if not same or same[label] is None or q['source'] is None:
                continue
            saved = q['source']['diagonalMetres']
            actual = same[label]
            intervals = [(lo,hi)for m,n,lo,hi in q['intervals']if m==1 and n in (12,24) and hi-lo>EDGE]
            samples.append([*key,saved,actual,intervals])
        by = Counter()
        for _,_,_,a,b,_ in samples:
            by['compared']+=1
            by['sameWithin1nm']+=abs(a-b)<=1e-9
        saved_peak=peak([sample_intervals(v,a)for _,_,_,a,b,v in samples])
        native_peak=peak([sample_intervals(v,b)for _,_,_,a,b,v in samples])
        proof[label]=dict(counts=by,largestDiagonalDifferenceMetres=max(abs(a-b)for _,_,_,a,b,_ in samples),
                          bestSavedScale=saved_peak,bestNativeScale=native_peak,rows=sorted(samples))
    print(json.dumps(proof,indent=1,sort_keys=True))

if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
