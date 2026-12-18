"""Place independently checked display ranges without assigning their owners."""
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import json,lzma,sys

B=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous',B/'EXP1056'/'coverage.py')
A=module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked,merge,plan,read,write


def requests(report):
    out=defaultdict(set)
    for r in json.loads(lzma.decompress(report.read_bytes()))['rows']:
        d,i,code,lo,hi,start,q,at,tag,known,end,unit,zero,paired,exact,copy,shorter,shifted,literal,same=r
        if not (exact or literal or known):
            continue
        key=d,i,None
        x=at+10
        assert lo<=start<q<at<x<end<=hi and at-q==310 and not shifted
        assert 0x8000<=tag<0xffff and (not copy or exact) and (not exact or unit and paired)
        assert not same or literal
        def add(a,z,label):
            assert lo<=a<z<=hi
            out[key].add((a,z,'boundedDisplayTail.'+label,1062,('outside',)))
        add(start,q,'fourCStrings')
        add(q,q+24,'firstUnitDirection')
        add(q+24,q+48,'prefixFieldsUnknown')
        add(q+48,q+56,'minusOneUnknown')
        add(q+56,q+152,'repeatedAttachmentPoints'if exact else 'pointTriplesUnknown')
        add(q+152,q+194,'middleFieldsUnknown')
        add(q+194,q+218,'projectionDirection'if exact else 'secondDirectionUnknown')
        add(q+218,q+274,'lateFieldsUnknown')
        add(q+274,q+282,'projectedLengthMetres'if exact else 'lengthFieldUnknown')
        add(q+282,q+298,'interveningFieldsUnknown')
        add(q+298,q+306,'projectedLengthCopy'if copy else 'footerValueUnknown')
        add(q+306,at,'tailWordUnknown')
        add(at,at+2,'sameArchiveClassTag'if known else 'shortClassWordUnknown')
        add(at+2,x,'twoSentinelWordsUnknown')
        fields=[(x+20,x+28,'firstCopyBitsUnknown'),(x+36,x+44,'secondCopyBitsUnknown'),
                (x+70,x+142,'identityMatrix')]
        fields.extend((x+j,x+j+4,'emptyCString')
                      for j in [198,202,206,210,306,310]+([326]if code>=9000 else [])+
                      ([370]if code>=11000 else []))
        p=x
        for a,z,label in fields:
            if a>p:
                add(p,a,'favouriteSettingsUnknown')
            add(a,z,label)
            p=z
        if literal and p<end:
            add(p,end,'literalMatchedSuffixUnknown')
    return out


def main(dest,source):
    wanted=requests(source)
    ledger={(d,i):r for d,i,r in read(186,'ledger')}
    layers=[{(d,i,j):r for d,i,j,r in checked(n,'delta') if j is None}for n in A.ATLAS_DELTAS]
    add=Counter()
    conflicts=defaultdict(Counter)
    updates=[]
    for h,(_,_,_,_,ss)in read(186,'atlas').items():
        for i,(family,size,_)in enumerate(ss):
            key=h[:8],i,None
            if not(request:=wanted.pop(key,None)):
                continue
            assert family=='Config-N-ResolvedFeatures'
            cur=ledger[h[:8],i]
            for layer in layers:
                if (old:=layer.get(key)):
                    cur=merge(cur,old,size)
            patch=plan(cur,request,conflicts)
            for a,z,k,_,prior in patch:
                assert prior=='outside'
                add[k]+=z-a
            if patch:
                updates.append([*key,patch])
    assert not wanted and not conflicts
    counts=json.loads((B/'EXP1056'/'counts.json').read_text())
    n=sum(add.values())
    counts.update(newExtractedBytes=n,byLabel=add,refinedByLabel={},conflicts=conflicts,
                  deltaSHA256=write(dest,sorted(updates)))
    counts['remainingBytes']['extracted']-=n
    counts['remainingResolvedFeatures']-=n
    counts['extractedExplicitUnknown']+=sum(n for k,n in add.items() if A.labelled_unknown(k))
    print(json.dumps(counts,sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
