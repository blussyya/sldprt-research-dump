from collections import Counter
from pathlib import Path
import json,lzma,sys

s=Path(sys.argv[1]); mode=sys.argv[2]
q=json.load(sys.stdin); rows=q["rows"]
assert len({(r['h'],r['i'],r['a'],r['z']) for r in rows})==len(rows)
base={(h,i,a,z) for h,i,c,a,z,*_ in json.loads((s/'EXP2115/component-scope.json').read_text())['rows']}
actual={(r['h'],r['i'],r['a'],r['z']) for r in rows}
if mode=='original':
    assert len(base)==983 and sum(z-a for h,i,a,z in base)==31128
u=Counter(); n=q['native']
assert len({tuple(r[:6]) for r in n})==len(n)
sources={tuple(r[:6]):r[6] for r in n}
addressed=set()
for h,cfg,k,j,d,p,m,count in n:
    u[k+':'+m]+=1
    u['completeOwnedFaceBodies']+=count>0
c=Counter(); competing=Counter(); archive=[]; compared=set(); codes=set()
for r in rows:
    h,i,a,z=(r[k] for k in ('h','i','a','z'))
    hits=r['hit']; name=[q for q in hits if q[6]]
    unique=hits[0] if len(hits)==1 else None
    c['candidate']+=1
    c['candidateMarker'+r['marker']]+=1
    c['exactBaseline']+=(h,i,a,z) in base
    c['noOwnFooter']+=not hits
    c['multipleOwnFooter']+=len(hits)>1
    c['oneOwnFooter']+=unique is not None
    if not unique:
        continue
    codes.add(r['c']); compared.add(h)
    m=unique[5]; tag=r['marker']
    source=(h,r['cfg'],unique[0],unique[2],unique[1],unique[3]); assert sources[source]==m
    addressed.add(source)
    c['marker'+tag+'VsNative'+m]+=1
    c['uniqueScope'+unique[0]]+=1
    c['sameFaceName']+=unique[6]
    c['sameBodyName']+=unique[7]
    c['displacedFooter']+=any(q for j,q in enumerate(r['shifts']) if j!=2)
    c['baselineUnique']+=(h,i,a,z) in base
    alt=[q for q in r['sibling'] if q[2]!=unique[1]]
    for q in alt:
        competing['marker'+tag+'VsNative'+q[6]]+=1
    c['differentPayloadSiblingFooter']+=bool(alt)
    c['differentPayloadSiblingSameFaceName']+=any(q[7] for q in alt)
    c['differentPayloadSiblingOwnedFaceCount']+=any(q[9]!=unique[8] for q in alt)
    c['differentPayloadSiblingFaceNodeRoster']+=any(q[10]!=unique[9] for q in alt)
    if tag!='1' or m!='1' or alt:
        archive.append(r)
assert all(r['marker']=='1' for r in rows)
assert all(len(r['hit'])==1 and r['hit'][0][5]=='1' for r in rows)
print(json.dumps(dict(physicalFooters=len({(r['h'],r['i'],r['z']) for r in rows}),counts=c,competing=competing,comparedParts=len(compared),codes=sorted(codes),
  nativeSources=u,nativeAddressed=Counter(sources[k] for k in addressed),missingBaseline=(sorted(base-actual) if mode=='original' else None),exceptions=archive),
  sort_keys=True,separators=(',',':')))
