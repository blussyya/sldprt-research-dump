"""Map checked operand fields without replacing earlier embedded annotations."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import lzma
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE=Path(__file__).resolve().parent.parent


def request(proof):
    wanted=defaultdict(set)
    results=json.loads(lzma.decompress(proof.read_bytes()))
    assert results['counts'].get('shiftedDimensionPass',0)==0
    for r in results['rows']:
        a,z=r['tag'],r['text']
        literal=r['layout']=='literal'
        if r['kind']=='long':
            p=r['valuePos']
            w=23 if literal else 2
            h=a+(22 if literal else 2)
            assert p==h+4+w and p+8<=z
            ranges=[(a,h,'dimensionTag'),(h,h+4,'dimensionZeroWordUnknown'),
                    (h+4,p,'dimensionWrapperTag'),(p,p+8,'dimensionValueF64'),
                    (p+8,z,'dimensionPayloadUnknown')]
        else:
            p,q,t=r['wrapper'],r['component'],r['following']
            assert a<p-2<p<q<t<t+6<=z
            ranges=[(a,p-2,'globalVariableTag'),(p-2,p,'globalZeroWordUnknown'),
                    (p,q,'globalWrapperTag'),(q,t,'globalComponentTag'),
                    (t,t+2,'globalFollowingShortTag'),(t+2,t+6,'globalWordTwoUnknown'),
                    (t+6,z,'globalPayloadUnknown')]
        for lo,hi,name in ranges:
            if lo<hi:
                wanted[r['file'][:8],r['stream'],None].add((lo,hi,'compiledLeftOperand.'+name,1239,('outside',)))
    return wanted


def main(proof,dest):
    wanted=request(proof)
    base={(h,i): r for h,i,r in read(186,'ledger') if (h,i,None) in wanted}
    prior=[{(h,i,j):v for h,i,j,v in checked(n,'delta') if (h,i,j) in wanted}
           for n in ATLAS_DELTAS if n!=1239]
    counts=json.loads((BASE/'EXP1238'/'counts.json').read_text())
    added,kept=Counter(),defaultdict(Counter)
    changes=[]
    for digest,(_,_,_,_,streams) in read(186,'atlas').items():
        h=digest[:8]
        for i,(kind,size,_) in enumerate(streams):
            key=h,i,None
            q=wanted.pop(key,None)
            if not q:
                continue
            assert kind=='Config-N'
            current=base.pop((h,i))
            for stage in prior:
                if patch:=stage.pop(key,None):
                    current=merge(current,patch,size)
            patch=plan(current,sorted(q),kept)
            if patch:
                changes.append([*key,patch])
            for a,z,new,_,old in patch:
                assert old=='outside'
                added[new]+=z-a
    assert not wanted and not base and not any(prior)
    assert added['compiledLeftOperand.dimensionValueF64']==56*8
    new=sum(added.values())
    unknown=sum(v for k,v in added.items() if labelled_unknown(k))
    counts.update(newExtractedBytes=new,refinedExtractedBytes=0,explicitUnknownChange=unknown,
                  byLabel=added,refinedByLabel={},affectedStreams=len(changes),conflicts=kept,
                  deltaSHA256=write(dest,sorted(changes)))
    counts['remainingBytes']['extracted']-=new
    counts['remainingConfigN']-=new
    counts['extractedExplicitUnknown']+=unknown
    print(json.dumps(counts,indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
