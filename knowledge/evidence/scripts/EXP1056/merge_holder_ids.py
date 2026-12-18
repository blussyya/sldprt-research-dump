"""Add verified thread-holder counts, ID copies, and string boundaries."""
from collections import Counter, defaultdict
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

BASE=Path(__file__).resolve().parents[1]
spec=spec_from_file_location('before', BASE/'EXP1044'/'coverage.py')
A=module_from_spec(spec)
spec.loader.exec_module(A)
from extend import checked, merge, plan, read, write


def requests(groups, copies):
    out=defaultdict(set)
    for r in json.loads(groups.read_bytes())['original']['records']:
        key=(r['file'][:8],r['stream'],None)
        a=r['payloadStart']
        out[key].add((a-23,a,'threadHolder.managerDeclaration',1056,('outside',)))
        out[key].add((a,a+4,'threadHolder.groupCount',1056,('outside',)))
        for group in r['rows']:
            p=a+group['at']
            assert group['owner'] is not None
            out[key].add((p,p+4,'threadHolder.holeWizardId',1056,('outside',)))
            out[key].add((p+4,p+8,'threadHolder.slotCount',1056,('outside',)))
            for slot in group['slots']:
                b,c=a+slot['at'],a+slot['featureAt']
                out[key].add((b,c,'threadHolder.slotClass',1056,('outside',)))
                out[key].add((c,c+4,'threadHolder.threadFeatureId',1056,('outside',)))
    for r in json.loads(copies.read_bytes())['original']['records']:
        key=(r['file'][:8],r['stream'],None)
        b,c=r['words']
        assert c==r['stampAt'] and c-b==15
        out[key].add((b,c,'threadHolder.prefixWordsUnknown',1056,('outside',)))
        out[key].add((c,c+4,'threadHolder.keywordDocumentId',1056,('outside',)))
        for a,z in r['strings']:
            out[key].add((a,z,'threadHolder.emptyCString',1056,('outside',)))
        a=r['ownerAt']
        out[key].add((a,a+4,'threadHolder.copiedHoleWizardId',1056,('outside',)))
    return out


def main(dest, groups, copies):
    spans=requests(groups,copies)
    ledger={(d,i):r for d,i,r in read(186,'ledger')}
    layers=[{(d,i,j):r for d,i,j,r in checked(n,'delta') if j is None}for n in A.ATLAS_DELTAS]
    add=Counter()
    conflicts=defaultdict(Counter)
    update=[]
    for h,(_,_,_,_,ss) in read(186,'atlas').items():
        for i,(family,size,_) in enumerate(ss):
            key=(h[:8],i,None)
            if not (request:=spans.pop(key,None)):
                continue
            assert family=='Config-N'
            r=ledger[h[:8],i]
            for layer in layers:
                if x:=layer.get(key):
                    r=merge(r,x,size)
            patch=plan(r,request,conflicts)
            for a,z,label,*_ in patch:
                add[label]+=z-a
            if patch:
                update.append([*key,patch])
    assert not spans
    counts=json.loads((BASE/'EXP1044'/'counts.json').read_text())
    n=sum(add.values())
    counts.update(newExtractedBytes=n,byLabel=add,refinedByLabel={},conflicts=conflicts,
                  deltaSHA256=write(dest,sorted(update)))
    counts['remainingBytes']['extracted']-=n
    counts['remainingConfigN']-=n
    counts['extractedExplicitUnknown']+=sum(n for k,n in add.items() if A.labelled_unknown(k))
    print(json.dumps(counts,sort_keys=True,indent=2))


if __name__=='__main__':
    main(*map(Path,sys.argv[1:]))
