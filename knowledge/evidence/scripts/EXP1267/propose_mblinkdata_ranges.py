"""Check every MBLinkData interval against the original stream map."""
from collections import Counter
import json
import lzma
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP183'))
from arrays import inputs

def main(fixtures,maps,closed,out):
    traced={r['sha']:r for r in json.loads(lzma.decompress(closed.read_bytes()))}
    rows=[]
    labels=Counter()
    tally=Counter()
    seen=set()
    for f in inputs(fixtures,maps):
        h,code=f['sha'],f['version']
        if h in seen:
            continue
        seen.add(h)
        for s in f['streams']:
            if s['type']!='MBLinkData':
                continue
            b=s['data']
            if b==bytes(6):
                spans=[(0,4,'pairCount'),(4,6,'nullObjectTag')]
                assert h not in traced
                tally['empty']+=1
            else:
                r=traced[h]
                assert len(b)==r['bytes'] and code==r['saveCode']
                assert r['trials'][0]['stop'] is None
                assert r['trials'][0]['cursor']==len(b)
                spans=r['atlasRanges']
                tally['nonempty']+=1
            cursor=0
            ranges=[]
            for a,z,name in spans:
                assert cursor==a<z<=len(b)
                label='mbLinkData.'+name
                labels[label]+=z-a
                ranges.append([a,z,label])
                cursor=z
            assert cursor==len(b)
            rows.append((h,s['id'],code,0,len(b),ranges))
    assert tuple(tally[k]for k in ('empty','nonempty'))==(49,3)
    tally.update(newBytes=sum(labels.values()),explicitUnknownBytes=sum(n for k,n in labels.items()if k.endswith('Unknown')))
    out.write_text(json.dumps(dict(totals=tally,labels=labels,rows=sorted(rows)),sort_keys=True,separators=(',',':'))+'\n')
    print(tally)

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
