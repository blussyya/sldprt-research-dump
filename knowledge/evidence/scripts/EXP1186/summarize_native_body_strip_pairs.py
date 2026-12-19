"""Group native-body fingerprints and compare the first emitted strip pair."""
from collections import Counter, defaultdict
import json
from pathlib import Path
import sys

def main(*files):
    groups = defaultdict(dict)
    for f in files:
        for r in json.loads(f.read_text())['rows']:
            groups[r['signature'],r['face']][r['h'],r['displayIndex']]=r
    C=Counter()
    joined=[]
    for (signature,face),values in sorted(groups.items()):
        v=sorted(values.values(),key=lambda q:(q['h'],q['displayIndex']))
        if len({q['h'] for q in v})<2:continue
        start=len({tuple(q['first']+q['second']) for q in v})>1
        C['faceGroups']+=1
        C['differentWriter']+=len({q['writer']for q in v})>1
        C['differentStarts']+=start
        C['differentCounts']+=len({q['n']for q in v})>1
        joined.append(dict(nativeBodySHA256=signature,face=face,differentStarts=start,
                           files=[{k:r[k]for k in ('h','displayIndex','writer','n','first','second')}for r in v]))
    C['differentBodies']=len({q['nativeBodySHA256']for q in joined})
    print(json.dumps(dict(counts=C,rows=joined),indent=1,sort_keys=True))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
