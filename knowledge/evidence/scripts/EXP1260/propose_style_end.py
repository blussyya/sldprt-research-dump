"""Add checked style-ending spans only where Config-N remains outside."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys


def read(path):
    if path.suffix == '.xz':
        return json.loads(lzma.decompress(path.read_bytes()))
    return json.loads(path.read_bytes())


def main(proof, gaps, output):
    wanted = defaultdict(list)
    for sha, code, stream, kind, a, z, left, right, _ in read(gaps)['rows']:
        if kind == 'Config-N':
            wanted[sha,stream].append((a,z,left,right))
    result = []
    labels = Counter()
    origin = Counter()
    counts = Counter()
    for sha, stream, code, begin, environment, scalar_count, spans, *_ in read(proof)['rows']:
        for a, z, left, right in wanted[sha,stream]:
            if a >= spans[-1][1] or z <= begin:
                continue
            proposed=[]
            prev=a
            for p,q,label in spans:
                x,stop=max(a,p),min(z,q)
                if stop<=x:
                    continue
                assert prev<=x
                prev=stop
                proposed.append([x,stop,'styleEnd.'+label])
                labels[label]+=stop-x
                origin[str((left,right))]+=stop-x
            if not proposed:
                continue
            n=sum(y-x for x,y,_ in proposed)
            counts['withProposals']+=1
            counts['fullyCoveredGaps']+=n==z-a
            result.append([sha,stream,code,a,z,proposed])
    counts['mappedBytes']=sum(labels.values())
    counts['unknownBytes']=sum(n for label,n in labels.items() if label.endswith('Unknown'))
    counts['sourceStreams']=len({(r[0],r[1]) for r in result})
    counts['sourceParts']=len({r[0] for r in result})
    output.write_text(json.dumps(dict(totals=counts,byLabel=labels,byNeighbors=origin,rows=sorted(result)),
                                 sort_keys=True,separators=(',',':'))+'\n')


if __name__ == '__main__':
    main(*map(Path,sys.argv[1:]))
