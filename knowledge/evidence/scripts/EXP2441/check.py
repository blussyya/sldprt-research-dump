from collections import defaultdict, Counter
from hashlib import sha256
import json
import sys

totals=Counter()
out=[]
for r in json.load(sys.stdin):
    for f in r['frames']:
        n=f['audited']
        counts=n['ownedAttributeTypes']
        assert counts.get('EDGE',0)==counts.get('VERTEX',0)==0
        totals.update({k:n[k] for k in ('faces','edges','vertices')})
        scopes={'h':r['h'],'code':r['code'],'source':f['source'],'expandedSha256':f['expandedDigest'],
                'counts':{k:n[k] for k in ('faces','edges','vertices')},'attributeCountsByOwner':counts}
        if r['code']==629:
            assert r['h'].startswith('ab35db15') and len(n['legacy'])==17 and not n['faceTail']
            F=defaultdict(set); S=defaultdict(list); G=defaultdict(list)
            for at,face,car,p,z,v in n['legacy']:
                v=tuple(v)
                F[face].add(v)
                S[car].append((face,v))
                G[v].append([face,car,p,z])
            assert len(F)==14 and len(S)==11 and len(G)==14
            dup=[g for g in G.values() if len(g)>1]
            assert len(dup)==3 and all(len({v[0] for v in g})==2 and len({v[1] for v in g})==1 for g in dup)
            assert sum(len(v)>1 for v in F.values())==3
            spans=sorted([p,z,at,face,car] for at,face,car,p,z,_ in n['legacy'])
            assert sum(z-p for p,z,*_ in spans)==136
            assert all(a[1]<=b[0] for a,b in zip(spans,spans[1:]))
            scopes.update({'legacyPairSpans':spans,'pairDigest':sha256(json.dumps(sorted(G)).encode()).hexdigest(),
                           'distinctPairs':len(G),'duplicateOwnersGroupedByLiteralPair':dup,
                           'facesWithTwoDifferentPairs':sorted(k for k,v in F.items() if len(v)==2)})
        if r['code']==3400:
            assert len(n['atoms'])==1 and len(n['atoms'][0][-1])==1
            b=n['atoms'][0][-1][0]
            assert len(n['faceTail'])==n['faces']
            vals=defaultdict(list)
            for at,face,car,p,z,v in n['faceTail']:
                assert len(v) in (2,3)
                vals[tuple(v)].append([face,car,p,z])
                assert b not in v
            aliases=[v for v in vals.values() if len(v)>1]
            scopes.update({'tailMatchesOwnBodyAtom':0,'bodyAtomSpan':n['atoms'][0][1:3],
                           'fullTailAliases':aliases,'scannedFaceTails':len(n['faceTail'])})
        out.append(scopes)
assert len(out)==13 and totals=={'faces':582,'edges':1511,'vertices':942}
assert sum(v.get('scannedFaceTails',0) for v in out)==379
assert sum(len(v.get('fullTailAliases',[])) for v in out)==1
print(json.dumps({'totals':totals,'files':out},sort_keys=True,separators=(',',':')))
