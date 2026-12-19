"""Map only name fields with a unique earlier FIN and endpoint witness."""
from collections import Counter,defaultdict
from importlib.util import module_from_spec,spec_from_file_location
from pathlib import Path
import json,lzma,sys

B=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('previous',B/'EXP1137'/'coverage.py')
A=module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked,merge,plan,read,write


def main(delta,names,evidence):
    J={(r['file'],r['stream'],r['owner']):r for r in json.loads(lzma.decompress(names.read_bytes()))['rows']}
    W=defaultdict(set)
    verified=0
    for r in json.loads(lzma.decompress(evidence.read_bytes())):
        if not r['witnesses']:
            continue
        v,=r['witnesses']
        src=J[r['file'],r['stream'],r['owner']]
        S={x['at']:x for x in src['rows']}
        h,i=r['file'][:8],r['stream']
        g=h,i,None
        rows=[q for q in v['checks']if len(q['complete'])==1]
        if len(rows)==r['count']:
            p=src['countAt']
            W[g].add((p,p+2,'countedChamfer.sourceCount'))
        for q in rows:
            row=S[q['at']]
            verified+=1
            p=row['at']+22
            W[g].add((p,p+16,'countedChamfer.edgeMarker'))
            for j,(at,_,_,_)in enumerate(row['roleNames']):
                role=('positiveFinKey','negativeFinKey','startFaceKey','endFaceKey')[j]
                if j<2 and q['swappedFins']:
                    role='sharedFinKey'
                if j>=2 and q['swappedEndpoints']:
                    role='endpointKey'
                W[g].update(((at+8,at+12,'countedChamfer.faceOwner'),
                             (at+12,at+16,'countedChamfer.nativeFaceStamp'),
                             (at+16,at+20,'countedChamfer.'+role)))
    assert verified==37
    prev=[{(d,i,j):sp for d,i,j,sp in checked(n,'delta')if j is None and (d,i,j)in W}
          for n in A.ATLAS_DELTAS]
    ledger={(d,i):sp for d,i,sp in read(186,'ledger')if (d,i,None)in W}
    latest=json.loads((B/'EXP1137'/'counts.json').read_text())
    out,added,refined,conflicts=[],Counter(),Counter(),defaultdict(Counter)
    for h,(_,_,_,_,streams)in read(186,'atlas').items():
        for i,(kind,size,_)in enumerate(streams):
            key=h[:8],i,None
            if not (p:=W.pop(key,())):
                continue
            assert kind=='Config-N-ResolvedFeatures'
            spans=ledger[h[:8],i]
            for d in prev:
                if old:=d.get(key):
                    spans=merge(spans,old,size)
            accepted=tuple({'outside',*(tag for _,_,tag,*_ in spans if A.labelled_unknown(tag))})
            chosen=plan(spans,[(a,z,k,1147,accepted)for a,z,k in p],conflicts)
            if chosen:out.append([*key,chosen])
            for a,z,k,_,old in chosen:
                if old!='outside':assert A.labelled_unknown(old)
                (added if old=='outside'else refined)[k]+=z-a
    assert not W
    n=sum(added.values());known=sum(refined.values())
    latest.update(newExtractedBytes=n,refinedExtractedBytes=known,byLabel=added,refinedByLabel=refined,
                  conflicts=conflicts,byStream={'Config-N-ResolvedFeatures':n},affectedStreams=len(out),
                  deltaSHA256=write(delta,sorted(out)))
    latest['remainingBytes']['extracted']-=n
    latest['remainingResolvedFeatures']-=n
    latest['extractedExplicitUnknown']-=known
    print(json.dumps(latest,indent=1,sort_keys=True))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
