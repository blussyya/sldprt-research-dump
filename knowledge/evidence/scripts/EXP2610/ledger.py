"""Audit the checked metadata fences without changing the Original atlas."""
import base64,json,lzma,sys
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    d=json.load(sys.stdin)
    prior=base64.b64decode(d['prior']);fences=base64.b64decode(d['fences'])
    proofs=[base64.b64decode(x)for x in d['proofs']]
else:
    D=Path(sys.argv[2]).resolve()
    prior=(S/'EXP2609/ledger.json').read_bytes()
    fences=(S/'EXP2076/proof.json').read_bytes()
    proofs=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
assert digest(prior)=='9c790d9371a75f03c62f43b3db5d344e3b170c0f82cb30c4b942e2aed4eee7fc'
assert digest(fences)=='baa954fa9e4f82203e7ee4a9b3cddd9ccb8e94e0d808976f956c1b9c17d3cee4'
assert tuple(map(digest,proofs))==('61435911d55064e0da695b0b753553a50f0f1945ea56690676509bfa4684fc35','d1e4c8b131a929a651492bea0266c2feb5382297e2dc35058e52b545e5f67806')
p=json.loads(prior);assert p['through']==2609 and p['offsetNamespaces']['extracted']==6385879
assert p['offsetNamespaces']['cmgrOutside']==465442 and sum(p['counts'].values())==33
F=json.loads(fences)['rows']
expected=(
 dict(copyFiles=0,copyScopes=0,files=3,historyFiletimeTests=20043,historyU32Tests=20271,historyWindows=57,nonemptyNameWitness=57,windowBytes=20442,windows=57),
 dict(alsoSibling=0,boundedNonemptyStrings=1203,copyBytes=580,copyFiles=5,copyScopes=27,exactOwnNameCopy=51,files=24,historyFiletimeTests=64985,historyU32Tests=65261,historyWindows=69,nonemptyNameWitness=69,shiftTests=612,windowBytes=65468,windows=69))
for mode,P,E in zip(('original','net'),proofs,expected):
    Q=json.loads(lzma.decompress(P));assert Q['counts']==E
    assert not Q['timeRows']and not Q['timeOffsets']and not Q['refused']and not any(Q['shifted'].values())
    fences0={(h,i,c,first+8,z)for g,h,i,c,a,z,first,*_ in F if g==mode}
    assert len(fences0)==E['windows'] and sum(z-a for h,i,c,a,z in fences0)==E['windowBytes']
    last={};width=0
    for h,i,c,n,hs,a,z,x,end,cid,q,qe,mh,hq,he,hh,other in Q['rows']:
        assert (h,i,c,a,z)in fences0 and 0<=q<qe<=a<=x<end<=z<=n
        assert end-x==qe-q==he-hq and not other
        assert last.get((h,i,a,z),a)<=x;last[h,i,a,z]=end;width+=end-x
    assert len(Q['rows'])==E.get('exactOwnNameCopy',0) and width==E.get('copyBytes',0)
    assert len(last)==E['copyScopes'] and len({h for h,i,a,z in last})==E['copyFiles']
mapped=dict(p['priorOverlayMappedBytes']);mapped['CMgr']+=sum(p['counts'].values());assert mapped['CMgr']==40609
ledger=dict(p,through=2610,priorLedgerSHA256=digest(prior),counts={},extractedDelta=[],priorOverlayMappedBytes=mapped,priorOverlaySpanCount=p['priorOverlaySpanCount']+sum(len(x[3])for x in p['extractedDelta']))
assert ledger['priorOverlaySpanCount']==27976
pins={'EXP2609/ledger.json':digest(prior),'EXP2076/proof.json':digest(fences)}
print(json.dumps(dict(ledger=ledger,proposal=[],pins=pins),sort_keys=True,separators=(',',':')))
