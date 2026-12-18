"""Compare GUID ownership and body bounds at exactly the same saved state."""
from collections import Counter
import json
import lzma
from pathlib import Path
import sys


def read(path):
    return json.loads(lzma.decompress(path.read_bytes()))


def main(boxes,owners):
    boxes = {(f['file'],f['stream'],r['at']):r.get('matches',[])
             for f in read(boxes) for r in f['rows']}
    counts = Counter()
    rows = []
    for r in read(owners):
        k = r['file'],r['stream'],r['box']
        bounds = {(tuple(x[0]),x[2]) for x in boxes[k] if x[1]=='body'}
        guid = {(tuple(x[1]),x[4]) for x in r['hits'] if x[0]=='primary' and x[3]==12}
        shared = bounds & guid
        counts.update(records=1,box=bool(bounds),guid=bool(guid),both=bool(bounds and guid),
                      shared=bool(shared),sameCurrent=any(t[1] is None for t,_ in shared),
                      sameHistory=any(t[1] is not None for t,_ in shared),
                      uniqueState=len(shared)==1,bothButDifferent=bool(bounds and guid and not shared))
        rows.append([*k,len(bounds),len(guid),len(shared),sum(t[1] is None for t,_ in shared)])
    print(json.dumps(dict(counts=counts,rows=sorted(rows)),indent=1,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
