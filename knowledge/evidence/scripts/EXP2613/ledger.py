"""Audit the bounded Header2 tail copy checks without changing the atlas."""
import sys,json,lzma,base64
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    raw=[]
    for l in sys.stdin:
        if l.strip()=='END':break
        raw.append(l.strip())
    d=json.loads(''.join(raw));prior=base64.b64decode(d['prior'])
    proofs=[base64.b64decode(v)for v in d['proofs']];sources=[base64.b64decode(v)for v in d['sources']]
else:
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2612/ledger.json').read_bytes()
    proofs=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
    sources=[(S/f'EXP2597/{m}.json.xz').read_bytes()for m in ('original','net')]
assert digest(prior)=='a2e0597dfb541372a686598eba2718dfea1cd69d21305d8e1b46e6f9b7ab35c2'
assert list(map(digest,proofs))==["b8ec3ad725839287a6035ed29ac8995320593a68a4e37cb6685f105e498c5aac","92fd816030a208497b3d1116afb28e99e69137edc842b2368a2dd8a272d8e92b"]
assert list(map(digest,sources))==["217772455d1234bced0a4648d8f2011385b1c0b4a31dc19d7c6d22676b256a38","74adef5ddb74e177653016972da18a94da24be6c20e904f34f7782b4e026e584"]
p=json.loads(prior);assert p['through']==2612 and p['offsetNamespaces']['extracted']==6383334
for P,S0,ns,nb,nt in zip(proofs,sources,(127,390),(14732,37298),(14353,36140)):
    Q=json.loads(lzma.decompress(P));F=json.loads(lzma.decompress(S0))
    assert Q['counts']==dict(logRead=ns,scopes=ns,tailBytes=nb,timeTests=nt,widePrefixTests=nt)
    assert not Q['rows']and not Q['timeCounts']and not Q['stringCounts']
    left={(h,i,c,n,hs,at,w,exp)for h,i,c,n,hs,at,w,exp,_ in F['rows']}
    right={(h,i,c,n,hs,at,w,exp)for h,i,c,n,hs,at,w,exp,end,logend in Q['checked']}
    assert left==right and len(right)==ns
    assert all(logend<=end<=at and at+4+w==n for h,i,c,n,hs,at,w,exp,end,logend in Q['checked'])
    assert sum(w for h,i,c,n,hs,at,w,exp in right)==nb and sum(max(0,w-3)for h,i,c,n,hs,at,w,exp in right)==nt
assert not p['counts']and not p['extractedDelta']and p['priorOverlaySpanCount']==28614
ledger=dict(p,through=2613,priorLedgerSHA256=digest(prior),counts={},extractedDelta=[])
pins={'EXP2612/ledger.json':digest(prior)}
pins.update({f'EXP2597/{m}.json.xz':digest(B)for m,B in zip(('original','net'),sources)})
print(json.dumps(dict(ledger=ledger,proposal=[],pins=pins),sort_keys=True,separators=(',',':')))
