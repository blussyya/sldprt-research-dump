"""Compare the binary word to the independently read annotation view list."""
from collections import Counter
import gzip
import json
import lzma
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parent.parent


def main(scope):
    source=json.loads(gzip.decompress((BASE/'EXP333'/'ranges.json.gz').read_bytes()))
    view_counts={(r[0][:8],r[1],r[-2]):(r[6]-r[5]-4)//4 for r in source}
    out=Counter()
    for f,i,code,body,flag,_ in json.loads(lzma.decompress(scope.read_bytes())):
        if (f,i,body) in view_counts:
            out[view_counts[f,i,body],flag]+=1
    print(json.dumps([dict(views=n,word=value,records=k)for (n,value),k in sorted(out.items())],indent=1))


if __name__=='__main__':
    main(Path(sys.argv[1]))
