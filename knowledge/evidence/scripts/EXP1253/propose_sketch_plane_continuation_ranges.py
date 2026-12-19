"""Map the checked sketch gap without assigning the remaining settings."""
from collections import Counter,defaultdict
import json
import lzma
from pathlib import Path
import sys

def load(p):
    return json.loads(lzma.decompress(p.read_bytes()) if p.suffix=='.xz' else p.read_text())

def main(source,lists,dest):
    proof=load(source)
    typed={(r['file'],r['stream'],r['at']) for r in load(lists)['rows']}
    assert proof['counts']['matched']==proof['counts']['relationBounds'] and not proof['missed']
    counts=Counter()
    ranges=defaultdict(list)
    for r in proof['rows']:
        a,z,p,v,reg,chains,flag=(r[k] for k in ('a','z','empty','fieldStart','region','chains','planeFlag'))
        assert r['boundary']==z and z==flag+19 and flag==chains+12
        assert r['pointCounterMatch'] and r['pointCount']==1 and r['words'][1:]==[2,1,1]
        assert reg==p+82 and p>a and v+20<p
        listed=(r['file'],r['stream'],a+14) in typed
        first='suObListClassTag' if listed else 'auxiliaryListShortTag'
        fields=[(a,a+4,'emptyArityTwoAndThreeCounts'),(a+4,a+14,'afterRelationWordsUnknown'),
                (a+14,a+16,first),(a+16,a+18,'auxiliaryListCount'),
                (a+18,v+8,'beforeEntityCountersUnknown'),
                (v+8,v+12,'pointIdCounter'),(v+12,v+16,'lineIdCounter'),(v+16,v+20,'arcIdCounter'),
                (v+20,p,'afterEntityCountersUnknown'),(p,p+4,'emptyCString'),
                (p+4,reg,'sketchSettingsUnknown')]
        if r['regionWidth']==4:
            fields.extend(((reg,reg+2,first),(reg+2,reg+4,'regionsListCount')))
        elif r['regionWidth']==2:
            fields.append((reg,reg+2,'nullRegionsObject'))
        else:
            raise ValueError('unverified region list width')
        fields.extend(((reg+r['regionWidth'],chains,'beforeContourCountsUnknown'),
                       (chains,chains+4,'contourCount'),(chains+4,chains+8,'contourCountCopy'),
                       (chains+8,flag,'beforePlaneModeUnknown'),(flag,flag+1,'referencePlaneMode'),
                       (flag+1,z-2,'referencePlaneHeaderUnknown'),(z-2,z,'nullAxisObject')))
        cursor=a
        for lo,hi,name in fields:
            assert lo==cursor<hi
            label='sketchRelationPlane.'+name
            counts[label]+=hi-lo
            ranges[r['file'],r['stream']].append((lo,hi,label))
            cursor=hi
        assert cursor==z
    out=[]
    for (h,i),rows in sorted(ranges.items()):
        seq=sorted(rows)
        assert all(x[1]<=y[0] for x,y in zip(seq,seq[1:]))
        out.append((h,i,seq))
    dest.write_text(json.dumps(dict(counts=counts,rows=out),sort_keys=True,separators=(',',':'))+'\n')
    print(sum(counts.values()),sum(v for k,v in counts.items() if k.endswith('Unknown')),len(out))

if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
