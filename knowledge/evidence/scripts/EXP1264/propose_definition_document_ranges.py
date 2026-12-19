"""Locate the Definition header and last named environment frame."""
from collections import Counter
import json
import lzma
from pathlib import Path
import sys

HEAD=((0,4,'chordDenominatorCandidate'),(4,8,'bucketCandidateUnknown'),
      (8,12,'thirdWordUnknown'),(12,16,'binaryWordUnknown'),(16,20,'oneWordUnknown'))


def run(source,out):
    data=json.loads(lzma.decompress(source.read_bytes()))
    fields=Counter()
    rows=[]
    for file,i,code,end,words,_,_ in data['heading']:
        assert end in (16,20) and (words[-1]==1)==(end==20)
        items=[]
        for a,z,k in HEAD:
            if z<=end:
                label='definitionDocumentHead.'+k
                fields[label]+=z-a
                items.append((a,z,label))
        rows.append((file,i,code,0,end,items))
    for r in data['environments']:
        a,p,z=r['at'],r['startTransform'],r['endTransform']
        flag=r['flag']
        assert p==a+13 and z==p+36+72*flag and z<=r['end']
        block=[(a,p,'beforeTransformUnknown'),(p,p+3,'transformPrefixUnknown'),
               (p+3,p+4,'rotationPresent')]
        p+=4
        if flag:
            block.append((p,p+72,'rotation3x3'))
            p+=72
        block.extend(((p,p+24,'translation3Metres'),(p+24,z,'transformScale')))
        items=[]
        for lo,hi,name in block:
            label='definitionLastEnvironment.'+name
            items.append((lo,hi,label))
            fields[label]+=hi-lo
        rows.append((r['file'],r['stream'],r['code'],a,z,items))
    out.write_text(json.dumps(dict(spanBytes=fields,rows=sorted(rows)),sort_keys=True,separators=(',',':'))+'\n')
    print(sum(fields.values()),sum(n for k,n in fields.items() if k.endswith('Unknown')))

if __name__=='__main__':
    run(*map(Path,sys.argv[1:]))
