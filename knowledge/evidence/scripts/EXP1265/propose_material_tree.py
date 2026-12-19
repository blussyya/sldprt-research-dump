"""Add checked MATERIALTREE ranges to the original whole-stream gaps."""
from collections import Counter
from pathlib import Path
import json
import lzma
import sys


def load(path):
    return json.loads(lzma.decompress(path.read_bytes()) if path.suffix=='.xz' else path.read_bytes())


def main(proof,atlas,out):
    wanted={(h,i):(c,a,z) for h,i,c,a,z in load(atlas)}
    result=[]
    labels=Counter()
    for h,i,c,n,count,cases,curves,spans in load(proof)['rows']:
        assert wanted.pop((h,i))==(c,0,n)
        p=0
        for a,z,label in spans:
            assert p==a<z<=n
            p=z
            labels[label]+=z-a
        assert p==n
        result.append([h,i,c,spans])
    assert not wanted
    totals=dict(newBytes=sum(labels.values()),streams=len(result),
                explicitUnknownBytes=sum(n for k,n in labels.items() if k.endswith('Unknown')))
    out.write_text(json.dumps(dict(totals=totals,labels=labels,rows=sorted(result)),
                              sort_keys=True,separators=(',',':'))+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
