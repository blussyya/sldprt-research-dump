"""Bind the raw identifier comparison and proposal to the fixed Original frame scope."""
from collections import Counter,defaultdict
from hashlib import sha256
from pathlib import Path
import json,lzma,sys

orig,net,census,root,out=map(Path,sys.argv[1:])
O,N=[json.loads(p.read_bytes()) for p in [orig,net]]
assert len(O)==289 and len(N)==978 and json.load(open(census))['complete']==1000
base={(r['h'],r['stream'],r['frame']):r for r in json.load(lzma.open(root/'EXP1688/proof.json.xz'))['frames']}
prev=json.loads((root/'EXP1779/residual-proof.json').read_text())
candidates={'state':'storedStateOne','nom_geom_state':'storedNominalGeometryStateOne','lowest_node_id':'storedZeroLowerWord',
            'highest_node_id':'observedPositiveIdUpperBound','index_map_offset':'storedZeroIndexMapOffset'}
deltas=[];field=Counter();byCode=defaultdict(Counter)
for r in O:
    key=(r['h'],r['stream'],r['frame']);b=base[key]
    assert all(r[x]==b[x] for x in ('expandedDigest','streamDigest','bytes','code','config'))
    spans=[]
    for k,label in candidates.items():
        a,z,v=r['fields'][k];kind='u' if k in ('state','nom_geom_state') else 'd'
        assert (z-a)==(1 if kind=='u' else 4) and 0<=a<z<=b['bytes']
        if k=='highest_node_id':assert v>=r['ids'][2]
        elif kind=='u':assert v==1
        else:assert v==0
        field['BODY.'+k+'|'+kind]+=z-a
        byCode[str(r['code'])]['BODY.'+k+'|'+kind]+=z-a
        spans.append([a,z,'localBody.'+label,1804,'plain'])
    spans.sort()
    assert all(a[1]<=b[0] for a,b in zip(spans,spans[1:]))
    deltas.append([*key,spans])
assert sum(field.values())==4046 and len(deltas)==289
assert all(prev['remainingByDeclaredField'][k]==v for k,v in field.items())
assert all(prev['remainingBySaveCode'][c][k]==n for c,T in byCode.items() for k,n in T.items())
raw=(json.dumps(deltas,separators=(',',':'))+'\n').encode()
out.write_bytes(raw)
stats={}
for m,P in [('original',O),('net',N)]:
    C=Counter()
    for r in P:
        H=r['fields']['highest_node_id'][2]; lo=r['fields']['lowest_node_id']; o=r['fields']['index_map_offset']
        m0=r['ids'][2]
        assert H>=m0 and all(r['fields'][k][2]==1 for k in ('state','nom_geom_state'))
        assert lo is None or lo[2]==0<r['ids'][1]
        assert o is None or (o[2]==0 and r['nullMaps']['index_map'] is not None)
        C['highestEqual']+=H==m0
        C['highestAbove']+=H>m0
        C['maximumTransportEqual']+=H==r['refs']
        C['lowestPresent']+=lo is not None
        C['indexOffsetPresent']+=o is not None
        for controls in r['controls'].values():
            for _,match,full in controls:C['tests']+=1;C['isolated']+=match;C['compound']+=full
    stats[m]=dict(C)
assert stats['original']==dict(highestEqual=285,highestAbove=4,maximumTransportEqual=0,lowestPresent=289,indexOffsetPresent=289,tests=6531,isolated=1241,compound=0)
assert stats['net']==dict(highestEqual=970,highestAbove=8,maximumTransportEqual=3,lowestPresent=726,indexOffsetPresent=959,tests=21082,isolated=2946,compound=0)
print(json.dumps(dict(scope=stats,raw={p.name:sha256(p.read_bytes()).hexdigest() for p in (orig,net,census)},
    originalProposedBytes=4046,deltaDigest=sha256(raw).hexdigest()),sort_keys=True,separators=(',',':')))

