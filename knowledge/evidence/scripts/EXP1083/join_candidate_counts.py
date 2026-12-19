"""Join exact 0.02 source occurrences to independently measured ring counts."""
from collections import defaultdict
import json
import lzma
from pathlib import Path
import sys


def main(original, net, rings):
    want = defaultdict(list)
    files = set()
    summary = {}
    for name,path in (('original',original),('net',net)):
        report = json.loads(path.read_text())
        rows = report['rows']
        distinct = {r['file'] for r in rows}
        files |= distinct
        summary[name] = dict(records=len(rows), files=len(distinct),
                             negative=sum(r['sign'][-1]=='neg' for r in rows),
                             exactRows=sum(r['lastIsPointZeroTwo'] for r in rows),
                             countsByCode=report['counts'])
        for r in rows:
            if r['lastIsPointZeroTwo']:
                want[r['file']].append(r)
    grid = defaultdict(set)
    for path in sorted(rings.glob('checked-*.json.xz')):
        data = json.loads(lzma.decompress(path.read_bytes()))
        for r in data['rows']:
            if r['file'] in want:
                grid[r['file']].update(x['n'] for x in r['checks'] if x.get('same'))
    report = dict(summary=summary,allDistinctFiles=len(files),
                  exactCases=[[h,r,sorted(grid[h])] for h,r in sorted(want.items())])
    print(json.dumps(report,indent=1,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
