"""Map only component backup rows with a named native witness."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import sys

ol,nl,ob,nb=map(Path,sys.argv[1:])
labels=Counter()
delta=defaultdict(list)


def check(layout,body,apply):
    source=json.loads(layout.read_text())
    found=json.loads(body.read_text())
    counts=Counter()
    cases=[]
    for r,b in zip(source['rows'],found,strict=True):
        k=(r['file'],r['stream'],r['start'],r['atom'])
        assert k==(b['h'],b['stream'],b['start'],b['atom'])
        assert r['end']-r['start']==r['width']
        assert r['sourceOther']==b['second']
        scoped=bool(b['same'])
        naming=any(sum(v[2]) for v in b['same'])
        ok=scoped and naming
        shift=sum(bool(a or p) for a,p in zip(b['variantHits'][1:],b['priorVariantHits'][1:]))
        if ok:
            assert b['ptrHits']==0 and b['priorPtrHits']==0
            assert shift==int(r['sourceOther']==r['atom'])
        counts['namedSameScope']+=ok
        counts['sameScopeAtomOnly']+=scoped and not naming
        counts['siblingAtomOnly']+=not scoped and bool(b['siblings'])
        counts['current']+=bool(b['own'])
        counts['secondWordAliasesOnNamedRows']+=ok and r['atom']==r['sourceOther']
        counts['shiftAliasesOnNamedRows']+=shift if ok else 0
        counts['namedRowsEarlierOnly']+=ok and not b['own']
        q={**b,'rfSHA256':r['sha'],'width':r['width'],'rightComponent':r['right'],
           'variableWordAt':r['end']-64,'variableWord':r['handle']}
        cases.append(q)
        if apply and ok:
            a=r['start']
            parts=[(a,a+11,'topologyBodyBackup.prefixUnknown'),(a+11,a+15,'topologyBodyBackup.nativeBodyAtomLE32')]
            p=a+15
            if r['sourceOther']==r['atom']:
                parts.append((p,p+4,'topologyBodyBackup.repeatedAtomLE32'))
                p+=4
            parts.append((p,r['end'],'topologyBodyBackup.tailUnknown'))
            for x,y,l in parts:
                assert x<y
                labels[l]+=y-x
                delta[b['h'][:8],b['stream']].append([x,y,l,1655,'outside'])
    counts['total']=len(cases)
    assert counts['namedSameScope']+counts['sameScopeAtomOnly']+counts['siblingAtomOnly']==len(cases)
    return dict(counts=counts,layoutCounts=source['counts'],rows=cases)


original=check(ol,ob,True)
net=check(nl,nb,False)
assert (original['counts']['namedSameScope'],net['counts']['namedSameScope'])==(20,15)
print(json.dumps(dict(original=original,net=net,byLabel=labels,
                      delta=[[h,i,None,sorted(v)] for (h,i),v in sorted(delta.items())]),
                 sort_keys=True,separators=(',',':')))
