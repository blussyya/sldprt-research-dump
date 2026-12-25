"""Audit History footer framing counterexamples without changing the extracted atlas."""
import sys,json,lzma,base64,collections
from pathlib import Path
from hashlib import sha256
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    raw=[]
    for l in sys.stdin:
        if l.strip()=='END':break
        raw.append(l.strip())
    d=json.loads(''.join(raw));prior=base64.b64decode(d['prior']);P=[base64.b64decode(v)for v in d['proofs']]
else:
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2620/ledger.json').read_bytes()
    P=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
assert digest(prior)=='1d8348b404ea66467d2ce29dc6369f070aa627f3614339f878a01cc62c2fbece'
assert list(map(digest,P))==["2987985833f506e67a90e391488f9a357057a107c6c434be2453b3e9f4570810","d7e74e2008d4e7ea21c592a55a47a686979f4e4b691fba10b25750fffbc555aa"]
O,N=[json.loads(lzma.decompress(x))for x in P]
for mode,D,ns,n22,zeros,ncore in zip(('original','net'),(O,N),(217,1000),(216,1000),(216,993),(175,661)):
    assert D['counts']==dict(coreFiles=ncore,filetimeTests=n22*30,firstFourZero=zeros,listRead=ns,streams=ns,tail22=n22,u32Tests=n22*19,zeroOrImplausibleFiletimeMatches=16)
    assert not D['matched']and not D['rows']and len(D['scopes'])==n22
    assert len({(h,i)for h,i,c,n,hs,a in D['scopes']})==n22 and all(n-a==22 for h,i,c,n,hs,a in D['scopes'])
    assert len(D['noTail'])==ns-n22
    scopes={(h,i):(c,n,a)for h,i,c,n,hs,a in D['scopes']}
    for h,i,c,n,a,z,k in D['exceptions']:
        c0,n0,e=scopes[h,i];assert(c,n)==(c0,n0)
        assert (a,z)==(e,e+4)if k=='firstWordNonzero'else(a,z)==(e+18,e+19)
assert O['byTailWidth']=={'0':1,'22':216}and N['byTailWidth']=={'22':1000}
assert O['noTail'][0][2]==629 and not O['exceptions']
assert collections.Counter((r[2],r[-1])for r in N['exceptions'])=={(11000,'firstWordNonzero'):3,(4400,'firstWordNonzero'):2,(8000,'firstWordNonzero'):1,(7000,'firstWordNonzero'):1,(11000,'byte18Nonzero'):1}
positions=[k for k in range(22)if O['zeroCounts'][k]==216 and N['zeroCounts'][k]==1000]
runs=[]
for k in positions:
    if runs and runs[-1][1]==k:runs[-1][1]+=1
    else:runs.append([k,k+1])
assert runs==[[1,4],[9,12],[15,18],[19,22]]
p=json.loads(prior);assert p['through']==2620 and p['offsetNamespaces']['extracted']==6382376 and not p['counts']and not p['extractedDelta']
ledger=dict(p,through=2621,priorLedgerSHA256=digest(prior),counts={},extractedDelta=[])
pins={'EXP2620/ledger.json':digest(prior),'EXP169/archive.js':digest((S/'EXP169/archive.js').read_bytes())}
print(json.dumps(dict(ledger=ledger,proposal=[],pins=pins),sort_keys=True,separators=(',',':')))
