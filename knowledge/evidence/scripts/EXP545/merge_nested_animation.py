"""EXP-545. Map nested animation fields and bounded opaque bodies."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,543)]
from extend import checked,merge,plan,read,write
from coverage import ATLAS_DELTAS,labelled_unknown


def proposed(source):
    out={}
    for d,i,j,c,kind,start,end,sv,av,mat,motion in json.loads(lzma.decompress(source.read_bytes())):
        assert j is None and kind=='Animator'
        rows=[]

        def add(p,q,label):
            assert start<=p<=q
            if p<q:
                rows.append((p,q,'animationNested.'+label,544,('outside',)))

        if sv:
            at,z,solvers=sv
            add(start,start+24,'zeroPrefixUnknown')
            add(start+24,start+28,'signedSentinel')
            add(start+28,start+32,'typeWord')
            add(start+32,at,'beforeCountUnknown')
            add(at,at+4,'solverCount')
            next_at=at+4
            for p,x,q,_,flag in solvers:
                assert next_at==p and q==x+32
                add(p,x,'solverClass')
                add(x,x+8,'solverFirstScalarUnknown')
                add(x+8,x+12,'solverWordUnknown')
                add(x+12,x+20,'solverF64EightUnknown')
                add(x+20,x+28,'solverF64ZeroUnknown')
                add(x+28,q,'solverSignedSentinel')
                next_at=q
            assert next_at==z
            add(z,end,'solverContinuationUnknown')

        if av:
            count,items,view,tail=av
            add(start,start+8,'beforeDurationUnknown')
            add(start+8,start+16,'durationF64')
            add(start+16,count,'beforeAttributeCountUnknown')
            add(count,count+4,'attributeCount')
            events=[(p,q,cl,False) for p,q,cl,_ in items]+[(p,q,cl,True) for p,q,cl,_ in tail]
            assert motion is not None
            for k,(p,q,cl,timed) in enumerate(events):
                if timed:
                    add(p-12,p-4,'viewKeyTimeF64')
                    add(p-4,p,'viewKeyOneWord')
                add(p,q,'attributeClassTag')
                add(q,q+20,'attributePrefixUnknown')
                if k+1<len(events):
                    t,x,z,ts=events[k+1]
                    limit=t-12 if ts else t
                else:
                    limit=end
                if cl=='moAnimViewpointAttribute_c' or timed:
                    add(q+20,q+92,'viewRotationF64')
                    add(q+92,q+100,'viewScalarUnknown')
                    add(q+100,q+124,'viewTranslationF64')
                    add(q+124,limit,'viewKeySettingsUnknown')
                else:
                    add(q+20,limit,'attributeBodyUnknown')
        assert rows and rows[-1][1]==end
        add(end,end+2,'oneBeforeFinalNameUnknown')
        # The repeated CString occupies the remaining bytes in the stream.
        out[d,i,j]=(rows,end+2)
    return out


def main(source,out):
    wanted=proposed(source)
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    deltas=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta') if j is None}
            for n in ATLAS_DELTAS]
    prev=json.loads((BASE/'EXP543/counts.json').read_text())
    left=Counter(prev['remainingBytes'])
    unknown=prev['extractedExplicitUnknown']
    added,conflict,edits=Counter(),defaultdict(Counter),[]
    for d,(_,_,_,_,streams) in read(186,'atlas').items():
        d=d[:8]
        for i,(kind,n,_) in enumerate(streams):
            key=d,i,None
            if not (args:=wanted.pop(key,[])):
                continue
            assert kind=='Animator'
            update,p=args
            update.append((p,n,'animationNested.repeatedStudyName',544,('outside',)))
            old=ledger[d,i]
            for delta in deltas:
                if patch:=delta.get(key):
                    old=merge(old,patch,n)
            new=plan(old,update,conflict)
            assert sum(q-p for p,q,*_ in new)==sum(q-p for p,q,*_ in update)
            edits.append([*key,new])
            for p,q,label,_,prior in new:
                assert prior=='outside'
                added[label]+=q-p
                left['extracted']-=q-p
                unknown+=(q-p)*labelled_unknown(label)
    assert not wanted and not conflict
    edits.sort(key=lambda v:v[:2])
    print(json.dumps(dict(deltaSHA256=write(out,edits),addedByLabel=added,newExtractedBytes=sum(added.values()),
                          remainingBytes=left,extractedExplicitUnknown=unknown,
                          expandedExplicitUnknown=prev['expandedExplicitUnknown'],
                          remainingResolvedFeatures=prev['remainingResolvedFeatures']),indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
