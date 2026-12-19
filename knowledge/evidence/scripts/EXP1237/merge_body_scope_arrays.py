"""Add the counted scope list without interpreting its member values."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import lzma
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE=Path(__file__).resolve().parent.parent


def request(source):
    wanted=defaultdict(set)
    report=json.loads(lzma.decompress(source.read_bytes()))
    assert all(c['ambiguous']==0 and not c.get('shiftedCount',0) for c in report['counts'].values())
    for r in report['rows']:
        a,k,e,t,z,n=(r[key] for key in ('at','countAt','last','chooser','end','n'))
        assert a<k<e<t<z and e==k+4+4*n and t==e+12
        owner=('precedingIndexedFeatureId' if r['indexedFeature'] and r['previousAgrees']
               else 'trailingFeatureWordUnknown')
        rows=((k,k+4,'memberCount'),(k+4,e,'memberValuesUnknown'),
              (e,e+4,owner),(e+4,t,'zeroTrailerUnknown'),
              (t,t+8,'chooserPrefixUnknown'),(t+8,z-2,'chooserTag'),(z-2,z,'chooserEntryCount'))
        group=wanted[r['file'][:8],r['stream'],None]
        for lo,hi,name in rows:
            group.add((lo,hi,'bodyScopeBridge.'+name,1237,('outside',)))
    return wanted


def main(source,dest):
    wanted=request(source)
    base={(h,i): r for h,i,r in read(186,'ledger') if (h,i,None) in wanted}
    prior=[{(h,i,j): v for h,i,j,v in checked(n,'delta') if (h,i,j) in wanted}
           for n in ATLAS_DELTAS if n!=1237]
    counts=json.loads((BASE/'EXP1236'/'counts.json').read_text())
    adds,kept=Counter(),defaultdict(Counter)
    changes=[]
    for digest,(_,_,_,_,streams) in read(186,'atlas').items():
        h=digest[:8]
        for i,(kind,size,_) in enumerate(streams):
            key=h,i,None
            q=wanted.pop(key,None)
            if not q:
                continue
            assert kind=='Config-N-ResolvedFeatures'
            current=base.pop((h,i))
            for stage in prior:
                if patch:=stage.pop(key,None):
                    current=merge(current,patch,size)
            patch=plan(current,sorted(q),kept)
            if patch:
                changes.append([*key,patch])
            for a,z,new,_,old in patch:
                assert old=='outside'
                adds[new]+=z-a
    assert not wanted and not base and not any(prior) and not kept
    new=sum(adds.values())
    unknown=sum(n for k,n in adds.items() if labelled_unknown(k))
    counts.update(newExtractedBytes=new,refinedExtractedBytes=0,explicitUnknownChange=unknown,
                  byLabel=adds,refinedByLabel={},affectedStreams=len(changes),conflicts=kept,
                  deltaSHA256=write(dest,sorted(changes)))
    counts['remainingBytes']['extracted']-=new
    counts['remainingResolvedFeatures']-=new
    counts['extractedExplicitUnknown']+=unknown
    print(json.dumps(counts,indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
