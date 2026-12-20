"""Check body atoms and keep only outside bytes from each bounded list."""
from collections import Counter,defaultdict
from pathlib import Path
import json
import sys

base,fast,lists_o,lists_n,body_o,body_n,independent=map(Path,sys.argv[1:])
sys.path.insert(0,str(base))
sys.path.insert(0,str(fast))
import coverage as a
from check_audit_merge import incremental

data=lambda p:json.loads(p.read_text())
original,net,second=data(lists_o),data(lists_n),data(independent)
assert original['rows']==second['rows']
natives=[data(body_o),data(body_n)]
outcomes=[]
for rset,wset in zip([original,net],natives):
    assert len(rset['rows'])==len(wset)
    valid=Counter()
    n=rset['counts']
    states=set()
    for r,w in zip(rset['rows'],wset):
        assert (r['file'],r['stream'],r['start'],r['atom'],r['sourceOther'])==(
            w['h'],w['stream'],w['start'],w['atom'],w['second'])
        assert w['priorVariantHits'][0] and w['same']
        assert any(sum(v[2]) for v in w['same'])
        assert w['cfg']==0
        assert not w['ptrHits'] and not w['priorPtrHits'] and not w['siblings']
        valid['current']+=bool(w['own'])
        valid['currentAndEarlier']+=bool(w['own']) and bool(w['same'])
        valid['onlyEarlier']+=not w['own']
        valid['earlierNameFields']+=sum(bool(sum(v[2])) for v in w['same'])
        valid['exactFullSuffixMatches']+=sum(sum(v[3]) for v in w['same'])+sum(w['nowTuple'])
        valid['otherWordNonzeroDifferentUnjoined']+=bool(w['second'] and w['second']!=w['atom'] and not w['secondOwn'] and not w['secondPrior'])
        valid['otherWordEqualsAtom']+=w['atom']==w['second']
        for d,x,y in zip([0,-4,-2,2,4],w['variantHits'],w['priorVariantHits']):
            if d and (x or y):
                assert d==4 and w['atom']==w['second']
                valid['shiftAlias']+=1
        states.update((w['h'],v[0]) for v in w['same'])
    valid['distinctEarlierStates']=len(states)
    outcomes.append(dict(counts=n,witnesses=valid,rows=wset))

targets={(h[:8],i):size for h,(_,_,_,_,streams) in a.read(186,'atlas').items()
         for i,(kind,size,_) in enumerate(streams) if kind=='Config-N-ResolvedFeatures'}
W={(r['file'][:8],r['stream']) for r in original['rows']}
ledger={(h,i):r for h,i,r in a.read(186,'ledger') if (h,i) in W}
for exp in a.ATLAS_DELTAS:
    for h,i,j,edits in a.checked(exp,'delta'):
        if j is None and (h,i) in W:
            ledger[h,i]=incremental(ledger[h,i],edits,targets[h,i])
out=defaultdict(list)
totals=Counter()
old=Counter()
known_overlap=Counter()
sites=[]
for r in original['rows']:
    h=r['file'][:8];i=r['stream']
    spans=[(r['listAt'],r['listAt']+2,'releaseBodyList.classReferenceUnknown'),
           (r['listAt']+2,r['start'],'releaseBodyList.rowCountLE16')]
    for p,_ in r['rows']:
        spans+=((p,p+11,'releaseBodyList.rowPrefixUnknown'),
                (p+11,p+15,'releaseBodyList.nativeBodyAtomLE32'),
                (p+15,p+r['width'],'releaseBodyList.rowTailUnknown'))
    coverage=Counter()
    for l,z,name in spans:
        clipped=0
        for a,b,k,*_ in ledger[h,i]:
            if b<=l:continue
            if a>=z:break
            u=max(a,l);v=min(b,z);n=v-u
            if k!='outside':
                old[k]+=n
                if name=='releaseBodyList.nativeBodyAtomLE32':known_overlap[k]+=n
            else:
                out[h,i].append([u,v,name,1651,'outside'])
                totals[name]+=n
            coverage[k]+=n
            clipped+=n
        assert clipped==z-l
    sites.append([h,i,r['listAt'],r['end'],coverage])

assert totals['releaseBodyList.nativeBodyAtomLE32']+sum(known_overlap.values())==4*4*len(original['rows'])
deltas=[[h,i,None,sorted(v)] for (h,i),v in sorted(out.items())]
print(json.dumps(dict(bodyTests=outcomes,byLabel=totals,oldLabels=old,atomWordOverlaps=known_overlap,sites=sites,delta=deltas),
                 sort_keys=True,separators=(',',':')))
