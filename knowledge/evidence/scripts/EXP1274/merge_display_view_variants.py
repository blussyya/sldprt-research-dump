"""Add the earlier transform, recovered table and verified view translations."""
from collections import Counter,defaultdict
import json
import lzma
from pathlib import Path
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP1273'))
from merge_display_view_lists import placements


def proof(path):
    return json.loads(lzma.decompress(path.read_bytes()))['rows']


def main(leading,variants,earlier,dest):
    wanted=defaultdict(list)

    def add(r,a,z,k,allow=('outside',)):
        wanted[r['file'][:8],r['stream'],None].append((a,z,'displayViewList.'+k,1274,allow))

    for r in proof(leading):
        a,p,q=r['at'],r['vectorAt'],r['end']
        add(r,a,a+1,'leadingRotationPresent')
        if r['hasRotation']:
            assert p-a==73
            add(r,a+1,p,'leadingRotation3x3')
        add(r,p,p+24,'leadingVectorUnknown')
        add(r,p+24,q,'leadingUnitScalar')
    for r in proof(variants):
        for a,z,k in placements(r):
            add(r,a,z,k)
    for r in proof(earlier):
        for w in r['rows']:
            if w['annotationExactFrame'] and w['annotationID']:
                add(r,w['vectorAt'],w['scaleAt'],'annotationTranslation3F64',('displayViewList.frameVectorUnknown',))
    prior=[{(h,i,j):p for h,i,j,p in checked(n,'delta') if (h,i,j) in wanted}
           for n in ATLAS_DELTAS if n!=1274]
    ledger={(h,i):p for h,i,p in read(186,'ledger') if (h,i,None) in wanted}
    adds,refined,kept=Counter(),Counter(),defaultdict(Counter)
    delta=[]
    change=0
    for sha,(_,_,_,_,streams) in read(186,'atlas').items():
        h=sha[:8]
        for i,(kind,n,_) in enumerate(streams):
            key=h,i,None
            w=wanted.pop(key,None)
            if not w:
                continue
            assert kind=='DisplayLists'
            r=ledger.pop((h,i))
            for layer in prior:
                if x:=layer.pop(key,None):
                    r=merge(r,x,n)
            patch=plan(r,sorted(w),kept)
            if patch:
                delta.append([*key,patch])
            for a,z,k,_,old in patch:
                (adds if old=='outside' else refined)[k]+=z-a
                change+=(z-a)*(int(labelled_unknown(k))-int(labelled_unknown(old)))
    assert not wanted and not ledger and not any(prior)
    C=json.loads((BASE/'EXP1273'/'counts.json').read_text())
    new=sum(adds.values())
    C.update(newExtractedBytes=new,refinedExtractedBytes=sum(refined.values()),proposedExtractedBytes=new,
             explicitUnknownChange=change,byLabel=adds,refinedByLabel=refined,affectedStreams=len(delta),
             conflicts=kept,deltaSHA256=write(dest,sorted(delta)))
    C['remainingDisplayLists']-=new
    C['remainingBytes']['extracted']-=new
    C['extractedExplicitUnknown']+=change
    print(json.dumps(C,indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
