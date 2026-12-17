"""EXP-531. Label newly bounded lists and correct the pre-handle word."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,529)]
from extend import checked,merge,plan,read,write
from coverage import ATLAS_DELTAS,labelled_unknown


def annotations(source):
    out=defaultdict(list)
    for d,i,_,_,_,_,dims,rels in json.loads(lzma.decompress(source.read_bytes())):
        dest=out[d,i,None]

        def add(p,q,k,allowed=('outside',)):
            assert p<=q
            if p<q:
                dest.append((p,q,k,530,allowed))

        for a,z,rows in dims:
            add(a,a+2,'sketchDimension.listCount')
            s=a+2
            for start,_,value,t,p,end,_,_,_,_,form,handles in rows:
                assert s==start<value<t<=p<=end
                add(start,value,'sketchDimension.parameterPrefixUnknown')
                add(value,value+8,'sketchDimension.valueF64')
                add(value+8,t,'sketchDimension.afterParameterUnknown')
                add(t,t+4,'sketchDimension.typeWord')
                add(t+4,t+6,'sketchDimension.preHandleWordUnknown',('outside','sketchDimension.handleCount'))
                add(t+6,t+8,'sketchDimension.valueFlag')
                if form=='offset':
                    assert not handles and end-p==4
                    add(t+8,p,'sketchDimension.handlePrefixUnknown')
                    add(p,p+2,'sketchDimension.offsetFirstWordUnknown')
                    add(p+2,end,'sketchDimension.offsetSecondWordUnknown')
                else:
                    h=handles[0][0]
                    add(t+8,h,'sketchDimension.handlePrefixUnknown')
                    for u,v,_,_ in handles:
                        assert h==u<v
                        add(u,v,'sketchDimension.handles')
                        h=v
                    assert h==p
                    add(p,end,'sketchDimension.dimensionTailUnknown')
                s=end
            assert s==z
        for a,z,_,rows in rels:
            add(a,a+2,'sketchRelation.listCount')
            s=a+2
            for start,end,_,off,_ in rows:
                assert s==start
                add(start,start+off,'sketchRelation.prefixFieldsUnknown')
                add(start+off,start+off+4,'sketchRelation.typeWord')
                add(start+off+4,end,'sketchRelation.handleBlock')
                s=end
            assert s==z

    for sha,i,_,_,_,dims,_ in checked(216):
        for _,_,rows in dims:
            for _,_,t,*_ in rows:
                out[sha[:8],i,None].append((t+4,t+6,'sketchDimension.preHandleWordUnknown',
                                           530,('sketchDimension.handleCount',)))
    return out


def main(source,out):
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    wanted=annotations(source)
    deltas=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta') if j is None}
            for n in ATLAS_DELTAS]
    prior=json.loads((BASE/'EXP529/counts.json').read_text())
    left=Counter(prior['remainingBytes'])
    unknown=prior['extractedExplicitUnknown']
    added,refined,conflicts,edits=Counter(),Counter(),defaultdict(Counter),[]
    for d,(_,_,_,_,streams) in read(186,'atlas').items():
        for i,(family,n,_) in enumerate(streams):
            key=d[:8],i,None
            if not (props:=wanted.pop(key,[])):
                continue
            assert family=='Config-N-ResolvedFeatures'
            old=ledger[d[:8],i]
            for delta in deltas:
                if patch:=delta.get(key):
                    old=merge(old,patch,n)
            edit=plan(old,props,conflicts)
            if edit:
                edits.append([*key,edit])
            for p,q,label,_,before in edit:
                if before=='outside':
                    added[label]+=q-p
                    left['extracted']-=q-p
                else:
                    refined[before]+=q-p
                    unknown-=(q-p)*labelled_unknown(before)
                unknown+=(q-p)*labelled_unknown(label)
    assert not wanted
    edits.sort(key=lambda r:r[:2])
    new=sum(added.values())
    print(json.dumps(dict(deltaSHA256=write(out,edits),newExtractedBytes=new,
                          addedByLabel=added,refinedByOldLabel=refined,conflicts=conflicts,
                          remainingBytes=left,extractedExplicitUnknown=unknown,
                          expandedExplicitUnknown=prior['expandedExplicitUnknown'],
                          remainingResolvedFeatures=prior['remainingResolvedFeatures']-new),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
