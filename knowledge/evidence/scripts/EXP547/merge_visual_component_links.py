"""EXP-547. Apply the display-state component link ranges."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

BASE=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(BASE/f'EXP{n}') for n in (200,545)]
from extend import checked,merge,plan,read,write
from coverage import ATLAS_DELTAS,labelled_unknown


def proposals(source):
    out=defaultdict(set)
    for d,i,j,c,k,state,tag,x,b,p,end,form,known in json.loads(lzma.decompress(source.read_bytes())):
        dest=out[d,i,j]

        def add(a,z,label):
            assert 0<=a<=z<=end
            if a<z:
                dest.add((a,z,'visualComponent.'+label,546,('outside',)))

        if state is not None:
            assert tag-state==56
            add(state,state+36,'stateAttributeClass')
            add(state+36,tag,'stateFlagsUnknown')
        add(tag,x,'componentClassTag')
        add(x,b,'innerTag')
        add(b,b+35,'zeroPrefixUnknown')
        if p-b>43:
            add(b+35,b+43,'beforeMarkerUnknown')
            add(b+43,b+59,'markerFF16')
            add(b+59,p,'bodyTailUnknown')
        else:
            add(b+35,p,'bodyTailUnknown')
        add(p,p+4,'featureIdCandidate' if known else 'firstWordUnknown')
        add(p+4,p+8,'secondWordUnknown')
        assert p+20==end
        add(p+8,end,'terminalWords')
    return out


def main(source,out):
    wanted=proposals(source)
    ledger={(d,i):rows for d,i,rows in read(186,'ledger')}
    deltas=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')} for n in ATLAS_DELTAS]
    prev=json.loads((BASE/'EXP545/counts.json').read_text())
    left=Counter(prev['remainingBytes'])
    unknown=Counter(extracted=prev['extractedExplicitUnknown'],expanded=prev['expandedExplicitUnknown'])
    new=defaultdict(Counter)
    conflicts,edits=defaultdict(Counter),[]

    def finish(d,i,j,g,n):
        key=d,i,j
        if not (values:=wanted.pop(key,[])):
            return
        prev=g
        for delta in deltas:
            if patch:=delta.get(key):
                prev=merge(prev,patch,n)
        patch=plan(prev,values,conflicts)
        if patch:
            edits.append([*key,patch])
        scale='extracted' if j is None else 'expanded'
        for p,q,label,_,old in patch:
            assert old=='outside'
            new[scale][label]+=q-p
            left[scale]-=q-p
            unknown[scale]+=(q-p)*labelled_unknown(label)

    for d,(_,_,_,_,streams) in read(186,'atlas').items():
        d=d[:8]
        for i,(k,n,parts) in enumerate(streams):
            if k=='VisualStates':
                finish(d,i,None,ledger[d,i],n)
            if k=='VisualStates__ZLB':
                for j,p in enumerate(parts):
                    finish(d,i,j,p[-1],p[4])
    assert not wanted
    edits.sort(key=lambda r:(r[0],r[1],-1 if r[2] is None else r[2]))
    print(json.dumps(dict(deltaSHA256=write(out,edits),newBytes={k:sum(v.values()) for k,v in new.items()},
                          byLabel=new,conflicts=conflicts,remainingBytes=left,
                          extractedExplicitUnknown=unknown['extracted'],expandedExplicitUnknown=unknown['expanded'],
                          remainingResolvedFeatures=prev['remainingResolvedFeatures']),indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
