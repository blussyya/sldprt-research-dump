"""Mark the bounds of duplicate legacy geometry packets and their packed lists."""
from collections import Counter, defaultdict
from pathlib import Path
import json
import lzma
import sys

from coverage import ATLAS_DELTAS, checked, labelled_unknown, merge, read
from extend import plan, write

BASE = Path(__file__).resolve().parent.parent


def load(p):
    return json.loads(lzma.decompress(p.read_bytes()))


def request(source, native):
    proof={(q['file'],q['stream'],q['at']):q for q in load(native)['rows']}
    wanted=defaultdict(set)
    for r in load(source)['rows']:
        a,z,p,t=(r[k]for k in ('at','end','first','copy'))
        key=r['file'][:8],r['stream'],None
        row=proof.pop((key[0],key[1],a))
        assert r['code']==9000 and row['end']==z and not r['shiftedEnds']
        confirmed=bool(row['both'])
        ar=wanted[key]
        def mark(b,e,label):
            assert a<=b<=e<=z
            if b<e:
                ar.add((b,e,'legacyCopiedGeometry.'+label,1230,('outside',)))

        mark(a,p-8,'leadZeroBytesUnknown')
        for x in (p,t):
            mark(x-8,x-6,'shortMarkerOne')
            mark(x-6,x-4,'envelopeShortTag')
            mark(x-4,x,'numericMarkerOne')
            if confirmed:
                mark(x,x+24,'checkedBoxCenterWorldMetres')
                mark(x+24,x+32,'checkedBoxDiagonalMetres')
            else:
                mark(x,x+32,'numericCopyUnknown')
        start,_,_=r['lists'][0]
        mark(p+32,start,'betweenEnvelopeAndListsUnknown')
        for x,e,A in r['lists']:
            n=len(A)
            assert n in (6,10) and e==x+48+2*n and A[0]==0
            for j,k,name in (
                (0,2,'packedListShortTag'), (2,6,'packedListMarkerOne'),
                (6,10,'packedListZeroWordUnknown'), (10,14,'packedListCount'),
                (14,15,'packedListByteUnknown'), (15,19,'packedListMarkerThree'),
                (19,22,'packedListLeadUnknown'), (22,38,'packedListNumericSentinel'),
                (38,40,'packedListInitialZeroIndexUnknown'), (40,38+2*n,'packedListIndicesUnknown'),
                (38+2*n,48+2*n,'packedListTrailerUnknown')
            ):
                mark(x+j,x+k,name)
        mark(r['lists'][-1][1],t-8,'betweenListsAndCopyUnknown')
        mark(t+32,z-7,'bodyTailUnknown')
        mark(z-7,z-4,'footerFixedBytes')
        mark(z-4,z,'footerShortTags')
    assert not proof
    return wanted


def main(source, native, dest):
    wanted=request(source,native)
    ledger={(d,i): v for d,i,v in read(186,'ledger') if (d,i,None) in wanted}
    prior=[{(d,i,j):v for d,i,j,v in checked(n,'delta') if (d,i,j) in wanted}
           for n in ATLAS_DELTAS if n!=1230]
    counts=json.loads((BASE/'EXP1229'/'counts.json').read_text())
    counts.pop('independentlyChecked',None)
    adds,differences=Counter(),defaultdict(Counter)
    out=[]
    for h,(_,_,_,_,streams) in read(186,'atlas').items():
        d=h[:8]
        for i,(kind,length,_) in enumerate(streams):
            key=d,i,None
            terms=wanted.pop(key,None)
            if not terms:
                continue
            assert kind=='Config-N-ResolvedFeatures'
            cur=ledger.pop((d,i))
            for layer in prior:
                if patch:=layer.pop(key,None):
                    cur=merge(cur,patch,length)
            changes=plan(cur,sorted(terms),differences)
            if changes:
                out.append([*key,changes])
            for a,z,name,_,old in changes:
                assert old=='outside'
                adds[name]+=z-a
    assert not wanted and not ledger and not any(prior)
    n=sum(adds.values())
    u=sum(v for name,v in adds.items() if labelled_unknown(name))
    counts.update(newExtractedBytes=n,refinedExtractedBytes=0,explicitUnknownChange=u,byLabel=adds,
                  refinedByLabel={},affectedStreams=len(out),conflicts=differences,deltaSHA256=write(dest,sorted(out)))
    counts['remainingBytes']['extracted']-=n
    counts['remainingResolvedFeatures']-=n
    counts['extractedExplicitUnknown']+=u
    print(json.dumps(counts,indent=2,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
