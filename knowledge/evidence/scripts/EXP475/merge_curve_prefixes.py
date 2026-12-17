"""Place the checked curve and contact prefixes in the original atlas."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,472)]
from extend import checked, merge, plan, read, write
from coverage import ATLAS_DELTAS, labelled_unknown


def annotations():
    result=defaultdict(list)
    rows=json.loads((BASE/'EXP474/original.json').read_text())['ranges']
    for d,code,i,kind,*rec in rows:
        out=result[d[:8],i,None]

        def add(p,q,label):
            assert p<=q
            if p!=q:
                out.append((p,q,'curveReference.'+label,474,('outside',)))

        if kind=='profile':
            a,p,q,mid,n,save,u,selector,match,compared,same,paired,_=rec
            if not match:
                continue
            add(a,p,'declarations')
            add(p,p+2,'componentTag')
            add(p+2,q,'componentBodyUnknown')
            add(q,q+4,'featureID')
            add(q+4,q+8,'referenceWordUnknown')
            add(q+8,mid,'beforeVersionUnknown')
            add(mid,mid+4*n,'versionMarkers')
            add(mid+4*n,save,'zero')
            add(save,save+4,'version')
            if u is not None:
                add(save+4,u,'beforeUnitUnknown')
                add(u,u+8,'unit')
                add(u+8,u+9,'selectorUnknown')
                if paired:
                    add(u+9,u+17,'pairedMinusOne')
        elif kind=='wire':
            a,p,z,form,next_class=rec
            add(a,p,'wireDeclaration')
            add(p,p+24,'unitVector')
            add(p+24,p+36,'wireWordsUnknown')
            add(p+36,p+40,'wireSelector')
            if form==2:
                add(p+40,z-8,'wireZeros')
                add(z-8,z,'wireMinusOne')
        elif kind=='synchronization':
            a,p,q,z=rec
            add(a,p,'synchronizationDeclarations')
            add(p,p+2,'componentTag')
            add(p+2,q,'componentBodyUnknown')
            add(q,z,'groupWordsUnknown')
    for d,i,j,rows in checked(470,'delta'):
        out=result[d,i,j]
        for p,q,label,_,_ in rows:
            if label=='namingList.creationSecond':
                out.append((p,q,'namingList.featureNodeSecond',475,(label,)))
    return result


def main(out):
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    wanted=annotations()
    delta=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')}
           for n in ATLAS_DELTAS]
    old=json.loads((BASE/'EXP472/counts.json').read_text())
    left=Counter(old['remainingBytes'])
    unknown=old['extractedExplicitUnknown']
    added=Counter()
    refined=Counter()
    conflicts=defaultdict(Counter)
    edits=[]
    for d,(_,_,_,_,streams) in read(186,'atlas').items():
        for i,(kind,n,_) in enumerate(streams):
            key=(d[:8],i,None)
            requests=wanted.pop(key,None)
            if not requests:
                continue
            prior=ledger[d[:8],i]
            for change in delta:
                prior=merge(prior,change.get(key,[]),n)
            edit=plan(prior,requests,conflicts)
            if not edit:
                continue
            edits.append([*key,edit])
            for p,q,label,_,previous in edit:
                if previous=='outside':
                    added[label]+=q-p
                    left['extracted']-=q-p
                    if labelled_unknown(label):
                        unknown+=q-p
                else:
                    assert previous=='namingList.creationSecond'
                    refined[label]+=q-p
    assert not wanted
    edits.sort(key=lambda row:(row[0],row[1]))
    print(json.dumps(dict(deltaSHA256=write(out,edits),newExtractedBytes=sum(added.values()),
                          addedByLabel=added,refinedByLabel=refined,conflicts=conflicts,remainingBytes=left,
                          extractedExplicitUnknown=unknown,
                          remainingResolvedFeatures=old['remainingResolvedFeatures']-sum(added.values())),
                     indent=2,sort_keys=True))


if __name__=='__main__':
    main(Path(sys.argv[1]))
