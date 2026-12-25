"""Audit bounded negative metadata searches; no extracted interval changes."""
import sys,json,lzma,base64
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
source=(S/'EXP1113/checked-build-pairs.json.xz').read_bytes()
assert digest(source)=='1d3fde3f10b147f550725bb07dc48775f6ac73f38f1438434c10efc3dbf897bf'
if sys.argv[2]=='--stdin':
    raw=[]
    for l in sys.stdin:
        if l.strip()=='END':break
        raw.append(l.strip())
    d=json.loads(''.join(raw));prior=base64.b64decode(d['prior'])
    proofs=[base64.b64decode(v)for v in d['proofs']];scope=base64.b64decode(d['scope'])
else:
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2611/ledger.json').read_bytes()
    proofs=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
    scope=(D/'original-windows.json.xz').read_bytes()
assert digest(prior)=='45304e229104c1792f30561d67039e6eace12c7d3caf45acace6aec27ed968fc'
assert list(map(digest,proofs))==["25e9dc233e674bf7e5d53b42b872a468b8abbdc660f909ff6eb2cf91a1906418","a739cdf9299c4eff9717c548c4c1a80b381933110e790a9836df3da476d8cf42"]
assert digest(scope)=='a493be1f42bb8e3a0ae296dc8c21c9af52e8efb80f6a99ebc9bf72e745b3911f'
g=lzma.decompress(scope);assert digest(g)=='61d1003d83aea50c8656ff14e669929591c1d905387597feb212bc2d88f9f946'
G={(h,i,c,a,z,n)for h,i,c,a,z,l,r,n in json.loads(g)}
assert len(G)==18 and len({h for h,*_ in G})==1 and all(z-a==638 for h,i,c,a,z,n in G)
N=json.loads(lzma.decompress(source))['rows']
p=json.loads(prior);assert p['through']==2611 and p['offsetNamespaces']['extracted']==6383334
expected=(
 dict(bounded=18,boundedBytes=11484,pairTests=45324,sameFileBuildPair=18,sourceRows=18),
 dict(bounded=108,boundedBytes=150748,missingNext=970,missingPrevious=0,pairTests=599320,sameFileBuildPair=99,sourceRows=1078,unbounded=970))
for mode,P,E in zip(('original','net'),proofs,expected):
    Q=json.loads(lzma.decompress(P));assert Q['counts']==E and not Q['rows']and not Q['copies']and not Q['shifted']
    sources={(r['file'],r['stream'],r['code'],r['at']):r for r in N if r['sample']==f'rf2794-{mode}-creation-catalogue'and(r['anyHistory']or r['independentFiles'])and not any(a or b for s,a,b in r['controls'])}
    seen=set();tests=width=own=0
    for h,i,c,n,hs,mhs,a,z,t,cid,b,pn,pq in Q['checked']:
        key=h,i,c,t
        assert key in sources and key not in seen and a==t+40 and 0<=pn<pq<t<a<z<=n
        assert sources[key]['config']==cid
        seen.add(key);w=z-a;width+=w;own+=b
        tests+=sum(max(0,min(w-4,w-k-2))for k in (2,4,8,12))
        if mode=='original':assert (h,i,c,a,z,n)in G
        else:assert w!=638
    assert len(seen)==E['bounded']and width==E['boundedBytes']and tests==E['pairTests']and own==E['sameFileBuildPair']
    for h,i,c,t,reason,prev,nxt in Q['refused']:
        assert reason=='unbounded'and prev and not nxt and (h,i,c,t)in sources and(h,i,c,t)not in seen;seen.add((h,i,c,t))
    assert len(seen)==E['sourceRows']
    if mode=='net':assert seen==set(sources)
    assert len({r[0]for r in Q['checked']})==(1 if mode=='original'else 31)
mapped=dict(p['priorOverlayMappedBytes']);mapped['CMgr']+=sum(p['counts'].values());assert mapped['CMgr']==43154
ledger=dict(p,through=2612,priorLedgerSHA256=digest(prior),counts={},extractedDelta=[],priorOverlayMappedBytes=mapped,priorOverlaySpanCount=p['priorOverlaySpanCount']+sum(len(x[3])for x in p['extractedDelta']))
assert ledger['priorOverlaySpanCount']==28614
pins={'EXP1113/checked-build-pairs.json.xz':digest(source),'EXP2611/ledger.json':digest(prior),'Original CMgr gap scope through EXP2605':digest(scope)}
print(json.dumps(dict(ledger=ledger,proposal=[],pins=pins),sort_keys=True,separators=(',',':')))
