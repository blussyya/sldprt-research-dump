"""Map the anchored frame and keep its surrounding settings unknown."""
from collections import Counter,defaultdict
import json
import lzma
from pathlib import Path
import sys

FIELDS=((-137,-129,'negativeOneF64Unknown'),(-129,-105,'worldAnchorXYZ'),
        (-105,-81,'normalXYZ'),(-81,-15,'beforeMatrixUnknown'),(-15,0,'matrixPrefixUnknown'),
        (0,72,'rotation'),(72,96,'worldToLocalTranslation'),(96,105,'oneF64AndByteUnknown'))

def main(source,destination):
    proof=json.loads(lzma.decompress(source.read_bytes()))
    labels=Counter()
    ranges=defaultdict(list)
    assert len(proof['rows'])==proof['counts']['matchedFrame']==proof['counts']['coplanarAnchor']
    assert proof['counts']['shiftedNormal']==0
    for r in proof['rows']:
        p=r['at']
        assert r['left']<=p-137<p+105<=r['end']
        for a,z,name in FIELDS:
            label='anchoredSketchFrame.'+name
            ranges[r['file'],r['stream']].append((p+a,p+z,label))
            labels[label]+=z-a
    rows=[]
    for (h,i),spans in sorted(ranges.items()):
        seq=sorted(spans)
        assert all(a[1]<=z[0] for a,z in zip(seq,seq[1:]))
        rows.append((h,i,seq))
    destination.write_text(json.dumps(dict(counts=labels,rows=rows),sort_keys=True,separators=(',',':'))+'\n')
    print(sum(labels.values()),sum(n for k,n in labels.items() if k.endswith('Unknown')),len(rows))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
