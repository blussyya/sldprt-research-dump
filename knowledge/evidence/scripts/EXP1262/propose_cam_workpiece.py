"""Place verified workpiece packet fields only in original CAM outside spans."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys


def read(path):
    return json.loads(lzma.decompress(path.read_bytes()) if path.suffix=='.xz' else path.read_bytes())


def main(proof,gaps,out):
    wanted=defaultdict(list)
    source=read(gaps)
    for h,c,i,a,z,left,right in source['rows']:
        wanted[h,i].append((a,z))
    counts=Counter()
    labels=Counter()
    rows=[]
    for h,i,code,a,z,schema,n,positions,form,owner,spans in read(proof)['rows']:
        patch=[]
        for low,high in wanted[h,i]:
            p=max(low,a)
            q=min(high,z)
            if p>=q:
                continue
            cursor=p
            for x,y,label in spans:
                x,y=max(p,x),min(q,y)
                if x>=y:
                    continue
                assert cursor==x
                cursor=y
                patch.append([x,y,'camWorkpiece.'+label])
                labels[label]+=y-x
            assert cursor==q
            counts['cutGaps']+=1
            counts['closedGaps']+=low==p and high==q
        if patch:
            rows.append([h,i,code,a,z,patch])
    counts['newBytes']=sum(labels.values())
    counts['explicitUnknownBytes']=sum(v for k,v in labels.items() if k.endswith('Unknown'))
    counts['archivesWithNewBytes']=len(rows)
    counts['priorOutsideBytes']=source.get('priorOutsideBytes',sum(z-a for rr in wanted.values() for a,z in rr))
    counts['remainingOutsideBytes']=counts['priorOutsideBytes']-counts['newBytes']
    out.write_text(json.dumps(dict(totals=counts,labels=labels,rows=sorted(rows)),
                              sort_keys=True,separators=(',',':'))+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
