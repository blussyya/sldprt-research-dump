import json,lzma,sys
from pathlib import Path
S=Path(sys.argv[1])
out=[]
A=json.load(lzma.open(S/'EXP2101/proof.json.xz'))
for f in json.load(sys.stdin):
    rows=f['rows']
    key=[f['h'],f['stream'],f['frame'],f['expandedDigest']]
    coarse,=[l for h,i,j,d,l in A['scope'] if [h,i,j,d]==key]
    target={r['curve']:r for r in rows}
    retained=0
    for a,z,uv,order,c,d,H,n in coarse:
        if c not in target:continue
        r=target[c];assert uv==4 and [order,d,n]==[r['order'],r['companion'],r['n']]
        assert r['companionFieldStart']<=a<z
        retained+=z-a
    out.append(dict(key=key,curves=len(rows),compactRows=sum(r['n'] for r in rows),
        e2101CoarseBytes=retained,
        parameterWordWithheld=sum(loc is None for r in rows for loc in r['locations']),
        exactEcho={k:sum(y[k]=='bits' for r in rows for y in r['finite']) for k in ['chartTerminal','limit','fin']},
        allThreeEchoes=sum(all(v=='bits' for v in y.values()) for r in rows for y in r['finite']),
        allThreeEchoesWithNonzeroParm=sum(loc is not None and all(v=='bits' for v in y.values()) for r in rows for loc,y in zip(r['locations'],r['finite'],strict=True)),
        matches={k:sum(len(loc[k]) for r in rows for loc in r['locations'] if loc) for k in ('own','other','extra','displaced','interiorRows')},
        wrongOwnerTested=f['wrongOwnerTested'],wrongOwnerHits=f['wrongOwnerHits']))
print(json.dumps(out,sort_keys=True,separators=(',',':')))
