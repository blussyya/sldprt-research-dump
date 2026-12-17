"""EXP-539. Label checked inline tolerance bodies and their sketch lists."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,536)]
from extend import checked,merge,plan,read,write
from coverage import ATLAS_DELTAS,labelled_unknown


def annotations(source):
    out=defaultdict(list)
    for d,i,_,_,_,_,dims,rels in json.loads(lzma.decompress(source.read_bytes())):
        dest=out[d,i,None]

        def add(p,q,k,allowed=('outside',)):
            assert p<=q
            if p<q:
                dest.append((p,q,k,537,allowed))

        for a,z,rows in dims:
            add(a,a+2,'sketchDimension.listCount')
            s=a+2
            for start,_,value,t,p,end,_,_,_,_,form,handles,tolerance in rows:
                assert s==start<value<t<=p<=end
                add(start,value,'sketchDimension.parameterPrefixUnknown')
                add(value,value+8,'sketchDimension.valueF64')
                if tolerance:
                    tc,tb,te,_=tolerance
                    add(value+8,tc,'sketchDimension.afterParameterUnknown')
                    add(tc,tb,'dimensionTolerance.classTag')
                    add(tb,tb+4,'dimensionTolerance.modeU32')
                    add(tb+4,tb+8,'dimensionTolerance.beforeVariationUnknown')
                    add(tb+8,tb+16,'dimensionTolerance.firstVariationF64')
                    add(tb+16,tb+24,'dimensionTolerance.secondVariationF64')
                    add(tb+24,tb+33,'dimensionTolerance.settingsUnknown')
                    add(tb+33,tb+41,'dimensionTolerance.literalOneF64')
                    add(tb+41,tb+49,'dimensionTolerance.beforeCStringUnknown')
                    for j in (49,53):
                        add(tb+j,tb+j+4,'dimensionTolerance.emptyCString')
                    add(tb+57,tb+71,'dimensionTolerance.middleUnknown')
                    add(tb+71,tb+79,'dimensionTolerance.literalOneF64')
                    if te-tb==107:
                        add(tb+79,tb+93,'dimensionTolerance.lateUnknown')
                        for j in (93,97,101):
                            add(tb+j,tb+j+4,'dimensionTolerance.emptyCString')
                        add(tb+105,te,'dimensionTolerance.endUnknown')
                    else:
                        assert te-tb==87
                        add(tb+79,te,'dimensionTolerance.endUnknown')
                    add(te,t,'sketchDimension.afterParameterUnknown')
                else:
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

    return out


def main(source,out):
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    wanted=annotations(source)
    deltas=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta') if j is None}
            for n in ATLAS_DELTAS]
    prior=json.loads((BASE/'EXP536/counts.json').read_text())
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
