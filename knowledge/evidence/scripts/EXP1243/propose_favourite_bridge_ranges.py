"""Mark the two favourite gaps without assigning a meaning to their words."""
from collections import Counter, defaultdict
import json
import lzma
from pathlib import Path
import sys

def main(source, dest):
    raw = source.read_bytes()
    proof = json.loads(lzma.decompress(raw) if source.suffix=='.xz' else raw)
    assert proof['counts']['candidateGaps']==len(proof['rows']) and not proof['failed']
    counts = Counter()
    ranges = defaultdict(list)
    for r in proof['rows']:
        a,z,p=(r[k] for k in ('a','z','favoriteBody'))
        if r['form']=='first':
            assert (a,z)==(p+314,p+326)
            fields=((a,a+4,'minusOneBridgeWordUnknown'),(a+4,z,'firstBridgeZeroWordsUnknown'))
        elif r['form']=='second':
            assert (a,z)==(p+330,p+370)
            fields=((a,a+4,'secondBridgeLeadingZeroUnknown'),(a+4,a+8,'secondBridgeVariableWordUnknown'),
                    (a+8,z,'secondBridgeTrailingZeroWordsUnknown'))
        else:
            raise ValueError('unrecognized favourite bridge')
        for lo,hi,name in fields:
            ranges[r['file'],r['stream']].append((lo,hi,'parameterDisplayTail.'+name))
            counts['parameterDisplayTail.'+name]+=hi-lo
    result=[]
    for (h,i),rows in sorted(ranges.items()):
        seq=sorted(rows)
        assert all(x[1]<=y[0] for x,y in zip(seq,seq[1:]))
        result.append((h,i,seq))
    dest.write_text(json.dumps(dict(counts=counts,rows=result),sort_keys=True,separators=(',',':'))+'\n')
    print(sum(counts.values()),len(result))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
