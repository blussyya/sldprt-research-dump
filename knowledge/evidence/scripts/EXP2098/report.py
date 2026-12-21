"""Classify only typed pointer matches, preserving frame scope."""
from collections import Counter,defaultdict
import json
import sys

a=json.load(sys.stdin)
D=defaultdict(list)
counts=Counter()
rows=[]
for r in a:
    D[r['h'],r['config']].append(r)
for r in a:
    C=Counter()
    counts['nativeFrames']+=1
    counts['framesWithWorld']+=bool(r['world'])
    own_siblings=[x for x in D[r['h'],r['config']] if (x['stream'],x['frame'])!=(r['stream'],r['frame'])]
    counts['framesWithSibling']+=bool(own_siblings)
    assert not r['marks']
    for k,own,v,wrong,ident in r['unresolved']:
        assert wrong is None
        C[k,'fields']+=1
        t=80 if k.startswith('ATTRIB') else 12
        pool=[w for u in own_siblings for w in u['heads'] if w[1]==t]
        hit=[w for w in pool if w[0]==v]
        C[k,'typedSiblingIndex']+=bool(hit)
        C[k,'singleTypedSiblingIndex']+=len(hit)==1
        if t==12:C[k,'rawReciprocalIndex']+=any(w[3 if k=='BODY.next' else 2]==own for w in hit)
        else:C[k,'multiDefinitionSignaturesAtIndex']+=len({w[3] for w in hit})>1
        for s in (-2,-1,1,2):C[k,'shiftHits']+=any(w[0]==v+s for w in pool)
    consumed=sum(r['counts'].values())
    assert consumed>=2*len(r['unresolved'])
    L=(consumed-2*len(r['unresolved']))//2
    assert 2*len(r['unresolved'])+2*L==consumed
    counts['longPointers']+=L
    counts.update(r['counts'])
    counts.update({'|'.join(k):v for k,v in C.items()})
    rows.append([r['h'],r['config'],r['stream'],r['frame'],r['expandedDigest'],r['streamDigest'],
                 r['world'],L,sorted([*k,v] for k,v in C.items())])
assert counts=={
    'nativeFrames':289,'framesWithWorld':0,'framesWithSibling':263,'longPointers':10,
    'BODY.next:unresolved':568,'BODY.previous:unresolved':544,'ATTRIB_DEF.next:unresolved':5936,
    'ATTRIB_DEF.next|fields':2958,'ATTRIB_DEF.next|multiDefinitionSignaturesAtIndex':100,
    'ATTRIB_DEF.next|shiftHits':2903,'ATTRIB_DEF.next|singleTypedSiblingIndex':234,
    'ATTRIB_DEF.next|typedSiblingIndex':513,
    'BODY.next|fields':284,'BODY.next|rawReciprocalIndex':0,'BODY.next|shiftHits':0,
    'BODY.next|singleTypedSiblingIndex':0,'BODY.next|typedSiblingIndex':0,
    'BODY.previous|fields':272,'BODY.previous|rawReciprocalIndex':0,'BODY.previous|shiftHits':0,
    'BODY.previous|singleTypedSiblingIndex':0,'BODY.previous|typedSiblingIndex':0
}
print(json.dumps({'counts':counts,'scope':rows},sort_keys=True,separators=(',',':')))
