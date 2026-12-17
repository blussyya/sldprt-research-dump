"""EXP-529. Relabel checked fields in the original component body ranges."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,525)]
from extend import checked,merge,plan,read,write
from coverage import ATLAS_DELTAS,labelled_unknown


def payload(path):
    return json.loads(lzma.decompress(path.read_bytes()))


def annotations(source, ghosts):
    out=defaultdict(list)
    verified={(d,i,a) for d,i,_,a,_,_,_,_,found,*_ in payload(ghosts) if found}
    prior=('outside','topologyComponent.bodyUnknown','externalEdgeList.componentBodyUnknown',
           'vertexRef.componentBodyUnknown','recovered.externalUnknown','sketch.object')
    for d,i,c,a,z,route,_,v in payload(source):
        key=d[:8],i
        w=z-a
        p=out[*key,None]
        p.append((a,a+2,'componentBody.markerU16',527,prior))
        if w>=67:
            p.append((a+43,a+59,'componentBody.markerFF16',527,prior))
        if v is not None:
            assert w==83 and 17000<=v<=19000 and v%1000==0
            p.append((a+79,a+83,'componentBody.releaseCodeU32',527,prior))
        if (*key,a) in verified:
            p.append((a+15,a+19,'componentBody.ghostBodyIdU32',528,prior))
            verified.remove((*key,a))
    assert not verified
    return out


def main(source,ghosts,out):
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    wanted=annotations(source,ghosts)
    deltas=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta') if j is None}
            for n in ATLAS_DELTAS]
    prev=json.loads((BASE/'EXP525/counts.json').read_text())
    remaining=Counter(prev['remainingBytes'])
    unknown=prev['extractedExplicitUnknown']
    added,refined,skipped,total=Counter(),Counter(),defaultdict(Counter),Counter()
    edits=[]
    for d,(_,_,_,_,streams) in read(186,'atlas').items():
        for i,(kind,n,_) in enumerate(streams):
            key=(d[:8],i,None)
            proposals=wanted.pop(key,[])
            if not proposals:
                continue
            assert kind=='Config-N-ResolvedFeatures'
            rows=ledger[d[:8],i]
            for change in deltas:
                if patch:=change.get(key):
                    rows=merge(rows,patch,n)
            edit=plan(rows,proposals,skipped)
            if not edit:
                continue
            edits.append([*key,edit])
            for p,q,label,_,previous in edit:
                total[label]+=q-p
                if previous=='outside':
                    added[label]+=q-p
                    remaining['extracted']-=q-p
                else:
                    refined[previous]+=q-p
                    assert labelled_unknown(previous)
                    unknown-=q-p
    assert not wanted
    edits.sort(key=lambda r:(r[0],r[1]))
    n=sum(added.values())
    print(json.dumps(dict(deltaSHA256=write(out,edits),newExtractedBytes=n,
                          addedByLabel=added,refinedUnknownByOldLabel=refined,
                          mappedByLabel=total,conflicts=skipped,remainingBytes=remaining,
                          extractedExplicitUnknown=unknown,
                          expandedExplicitUnknown=prev['expandedExplicitUnknown'],
                          remainingResolvedFeatures=prev['remainingResolvedFeatures']-n),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
