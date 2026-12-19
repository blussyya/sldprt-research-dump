"""Record inline-document boundaries only where the selected native name agrees."""
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import json,lzma,sys

B=Path(__file__).resolve().parents[1]
a=spec_from_file_location('previous',B/'EXP1149'/'coverage.py')
A=module_from_spec(a)
a.loader.exec_module(A)
from extend import checked,merge,plan,read,write


def main(delta,evidence):
    W=defaultdict(set)
    groups=set()
    for r in json.loads(lzma.decompress(evidence.read_bytes()))['rows']:
        if not r['tests'][2]:continue
        assert r['tailBytes']==r['preferTail'] and not any(x for j,x in enumerate(r['tests'])if j!=2)
        h,i=r['file'][:8],r['stream']
        assert (h,i,r['at'])not in groups
        groups.add((h,i,r['at']))
        q=r['body'];tail=r['labelEnd'];f=r['featureAt'];d=r['docHeader']
        s=[(r['at'],q,'literalFaceClass'),(q,q+2,'nullContext'),(r['frAt'],r['docAt'],'literalFeatureLink'),
           (r['docAt'],r['docBody'],'inlineDocumentClass'if r['docLiteral']else'inlineDocumentShortTag'),
           (d,d+3,'documentHeaderFlagAndZero'),(d+3,d+7,'documentHeaderWordUnknown'),
           (r['labelStart'],tail,'savedConfigurationString'),(tail,tail+12,'configurationTailUnknown'),
           (f,f+4,'namedFeatureOwner'),(f+4,f+8,'nativeNameStamp')]
        if r['tailBytes']==16:
            s.append((tail+12,f,'longDocumentTailZeroWord'))
        for p,z,*x in r['handles']:
            s.append((p,z,'stringHandleTag'if x else 'stringObjectReference'))
            if x:s.append((z,x[0],'stringHandleText'))
        for p,z in r['inlineStrings']:
            s.append((p,z,'otherDocumentString'))
        gap=r['inlineStrings'][-1][-1]if r['inlineStrings']else d+7
        s.append((gap,r['labelStart'],'middleFieldsUnknown'))
        assert r['keyAt']==f+8
        for j in range(r['width']):
            p=r['keyAt']+4*j
            s.append((p,p+4,'nativeIntegerWord'+str(j+5)))
        for p,z,label in s:
            if p<z:W[h,i,None].add((p,z,'inlineFaceName.'+label))
    assert len(groups)==150
    prior=[{(d,i,j):rows for d,i,j,rows in checked(n,'delta')if j is None and (d,i,j)in W}
           for n in A.ATLAS_DELTAS]
    ledger={(d,i):r for d,i,r in read(186,'ledger')if (d,i,None)in W}
    counts=json.loads((B/'EXP1149'/'counts.json').read_text())
    adds,refs,conflicts,deltaRows=Counter(),Counter(),defaultdict(Counter),[]
    unknown=0
    for h,(_,_,_,_,streams)in read(186,'atlas').items():
        for i,(kind,size,_)in enumerate(streams):
            key=h[:8],i,None
            if not (V:=W.pop(key,())):continue
            assert kind=='Config-N-ResolvedFeatures'
            spans=ledger[h[:8],i]
            for d in prior:
                if p:=d.get(key):spans=merge(spans,p,size)
            allowed=tuple({'outside',*(k for _,_,k,*_ in spans if A.labelled_unknown(k))})
            C=plan(spans,[(a,z,k,1150,('outside',)if A.labelled_unknown(k)else allowed)for a,z,k in V],conflicts)
            if C:deltaRows.append([*key,C])
            for a,z,k,_,old in C:
                if old!='outside':assert A.labelled_unknown(old)
                (adds if old=='outside'else refs)[k]+=z-a
                unknown+=(z-a)*(A.labelled_unknown(k)-A.labelled_unknown(old))
    assert not W
    n=sum(adds.values());r=sum(refs.values())
    counts.update(newExtractedBytes=n,refinedExtractedBytes=r,byLabel=adds,refinedByLabel=refs,
                  affectedStreams=len(deltaRows),conflicts=conflicts,byStream={'Config-N-ResolvedFeatures':n},
                  verifiedInlineRecords=len(groups),deltaSHA256=write(delta,sorted(deltaRows)))
    counts.pop('eligibleByClass',None)
    counts['remainingBytes']['extracted']-=n
    counts['remainingResolvedFeatures']-=n
    counts['extractedExplicitUnknown']+=unknown
    print(json.dumps(counts,indent=1,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
