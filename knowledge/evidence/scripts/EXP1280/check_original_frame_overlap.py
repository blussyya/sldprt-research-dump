"""Check whether the independently verified frame bytes were already mapped."""
from collections import Counter,defaultdict
import json
import lzma
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parent.parent
sys.path.insert(0,str(BASE/'EXP1279'))
from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan


def report(p):
    return json.loads(lzma.decompress(p.read_bytes()))['rows']


def main(planes,points,dest):
    confirmed={}
    for r in report(points):
        if any(x['correct'][3] and not any(x[k][3] for k in ('swapped','mirror','shifted','transpose'))
               for x in r['pointChecks']):
            confirmed[r['file'],r['stream'],r['at']]=True
    wanted=defaultdict(list)

    def word(q,a,z,label):
        wanted[q['file'],q['stream'],None].append((a,z,'extrusionSetupFrame.'+label,1280,('outside',)))

    for q in report(planes):
        if not q['pairs']:
            continue
        p=q['at']
        if confirmed.get((q['file'],q['stream'],p)):
            word(q,p,p+72,'sketchAxes3x3')
            word(q,p+72,p+96,'sketchTranslation3Metres')
        else:
            for i,k in enumerate('XYZ'):
                word(q,p+24*i,p+24*i+16,'tangentialMatrixTermsUnknown')
                word(q,p+24*i+16,p+24*i+24,'capNormal'+k)
            word(q,p+72,p+88,'inPlaneTranslationUnknown')
            word(q,p+88,p+96,'normalTranslationMetres')
        word(q,p+96,p+104,'unitScalar')
    requested=sum(z-a for q in wanted.values() for a,z,*_ in q)
    ledger={(h,i):p for h,i,p in read(186,'ledger') if (h,i,None) in wanted}
    stages=[{(h,i,j):p for h,i,j,p in checked(n,'delta') if (h,i,j) in wanted}
            for n in ATLAS_DELTAS if n!=1280]
    C=json.loads((BASE/'EXP1279'/'counts.json').read_text())
    adds,kept=Counter(),defaultdict(Counter)
    delta=[]
    for sha,(_,_,_,_,streams) in read(186,'atlas').items():
        h=sha[:8]
        for i,(k,n,_) in enumerate(streams):
            key=h,i,None
            q=wanted.pop(key,None)
            if not q:
                continue
            assert k=='Config-N-ResolvedFeatures'
            p=ledger.pop((h,i))
            for old in stages:
                if x:=old.pop(key,None):
                    p=merge(p,x,n)
            patch=plan(p,sorted(q),kept)
            if patch:
                delta.append([*key,patch])
            for a,z,label,_,old in patch:
                assert old=='outside'
                adds[label]+=z-a
    assert not wanted and not ledger and not any(stages)
    n=sum(adds.values())
    m=sum(x for k,x in adds.items() if labelled_unknown(k))
    assert n+sum(sum(x.values()) for x in kept.values())==requested
    assert n==m==0 and not delta
    proof=dict(verifiedFrameBytes=requested,alreadyLocated=kept[1280],newLocated=0)
    dest.write_text(json.dumps(proof,indent=2,sort_keys=True)+'\n')


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
