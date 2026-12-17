"""EXP-543. Apply the animation archive fields to the byte maps."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,541)]
from extend import checked,merge,plan,read,write
from coverage import ATLAS_DELTAS,labelled_unknown


def proposed(source):
    out={}
    for d,i,j,c,kind,n,version,strings,a,result in json.loads(lzma.decompress(source.read_bytes())):
        rows=[]

        def add(p,q,label):
            assert 0<=p<=q<=n
            if p<q:
                rows.append((p,q,'animation.'+label,542,('outside',)))

        add(0,4,'releaseCode')
        add(4,30,'managerClass')
        add(30,34,'signedSentinel')
        add(34,38,'oneWordUnknown')
        add(38,59,'keyClass')
        for p,q,label in strings:
            add(p,q,label)
        assert a==strings[-1][1]
        if result:
            form,p,name,body,last_scalar=result
            if form==6:
                add(a,p,'zeroPrefixUnknown')
                add(p,p+4,'signedSentinel')
                add(p+4,p+8,'typeWord')
                add(p+8,p+34,'beforeF64Unknown')
                add(p+34,p+42,'minusOneF64')
                add(p+42,p+50,'nextScalarF64Unknown')
                add(p+50,p+83,'middleFieldsUnknown')
                add(p+83,p+87,'fourWordUnknown')
                assert name is not None
                add(p+87,name-2,'afterWordsUnknown')
            elif form==2:
                f=a+8 if p-a==36 else a
                add(a,f,'beforeScalarUnknown')
                add(f,f+8,'thousandF64Unknown')
                add(f+8,p,'beforeTypeUnknown')
                add(p,p+4,'signedSentinel')
                add(p+4,p+8,'typeWord')
                if p-a==20:
                    add(p+8,a+54,'afterTypeUnknown')
                    add(a+54,a+58,'signedSentinel')
                    tail=a+58
                else:
                    assert p-a==36
                    tail=p+8
                add(tail,name-2 if name else n,'afterTypeUnknown')
            else:
                raise AssertionError(form)
            if name:
                add(name-2,name,'oneWordUnknown')
                add(name,n,'repeatedStudyName')
        assert rows[-1][1]==(n if result else a)
        out[d,i,j]=rows
    return out


def main(source,out):
    wanted=proposed(source)
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    deltas=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in ATLAS_DELTAS]
    prior=json.loads((BASE/'EXP541/counts.json').read_text())
    left=Counter(prior['remainingBytes'])
    unknown=Counter(extracted=prior['extractedExplicitUnknown'],expanded=prior['expandedExplicitUnknown'])
    added=defaultdict(Counter)
    conflict,results=defaultdict(Counter),[]

    def finish(d,i,j,old,n):
        key=(d,i,j)
        if not (props:=wanted.pop(key,[])):
            return
        for delta in deltas:
            if patch:=delta.get(key):
                old=merge(old,patch,n)
        edits=plan(old,props,conflict)
        if edits:
            results.append([*key,edits])
        layer='extracted' if j is None else 'expanded'
        for p,q,label,_,prev in edits:
            assert prev=='outside'
            added[layer][label]+=q-p
            left[layer]-=q-p
            unknown[layer]+=(q-p)*labelled_unknown(label)

    for d,(_,_,_,_,streams) in read(186,'atlas').items():
        for i,(kind,n,parts) in enumerate(streams):
            if kind=='Animator':
                finish(d[:8],i,None,ledger[d[:8],i],n)
            elif kind=='Animator__ZLB':
                for j,p in enumerate(parts):
                    finish(d[:8],i,j,p[-1],p[4])
    assert not wanted
    results.sort(key=lambda r:(r[0],r[1],-1 if r[2] is None else r[2]))
    print(json.dumps(dict(deltaSHA256=write(out,results),newBytes={k:sum(v.values()) for k,v in added.items()},
                          byLabel=added,conflicts=conflict,remainingBytes=left,
                          extractedExplicitUnknown=unknown['extracted'],expandedExplicitUnknown=unknown['expanded'],
                          remainingResolvedFeatures=prior['remainingResolvedFeatures']),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
