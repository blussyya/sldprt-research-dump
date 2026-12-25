"""Match all original OLE physical allocation extents and audit the Net census."""
import base64,collections,json,lzma,sys
from hashlib import sha256
from pathlib import Path
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    d=json.load(sys.stdin)
    prior=d['prior'].encode()
    proofs=[base64.b64decode(x)for x in d['proofs']]
    previous=[base64.b64decode(x)for x in d['previous']]
else:
    D=Path(sys.argv[2]).resolve()
    prior=(S/'EXP2603/ledger.json').read_bytes()
    proofs=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
    previous=[(S/f'EXP2603/{m}.json.xz').read_bytes()for m in ('original','net')]
assert digest(prior)=='319c74b628c4ba7ff57d6fee0f44b673eee99323536a48381914ac2fe1949763'
assert tuple(map(digest,proofs))==('2d69d09e7e26d3b3b40454b712002868f6f521c84107956a7b83772655ed6722','d7da63ef4a9730bd5c9be31f91e2d961a25c99228de535f709a8d985ae86631f')
assert tuple(map(digest,previous))==('b58e38291161277d0db26f6ab105cb219388a621a00fb58cfdceb21218c8a168','64e55dca74d33dd3150ac5da1edff1dff230f360ae53e56719969f75acb30fdb')
p=json.loads(prior);assert p['through']==2603 and p['offsetNamespaces']['extracted']==6386852 and not p['counts']and not p['extractedDelta']
A=(S/'EXP186/atlas.json.xz').read_bytes()
assert digest(A)=='be6aab9ef850e599eabacaf6979c6bd4088c8852a4bdf23c37408a75fde1104f'
A=lzma.decompress(A);assert digest(A)=='a8504a2f67033937ba725703b685d2a935d1d3f3297fcff1c2548e5b0033294c'
atlas={h:q for h,q in json.loads(A).items()if q[1]=='ole'}
O,N=[json.loads(lzma.decompress(b))for b in proofs]
assert not {r[0]for r in O['rows']}&{r[0]for r in N['rows']}
for Q,P,files,skip,n,spans,e in zip((O,N),previous,(39,339),(178,661),(21081600,99837440),(51853,289427),(1192,12090)):
    assert Q['counts']==dict(ole=files,exactDirectoryAgreement=files,streamEntries=e,spans=spans,physicalBytes=n,gaps=0,gapBytes=0,overlaps=0,completeCoverage=files,modernSkipped=skip)
    assert not Q['refused']and len(Q['rows'])==files
    old=json.loads(lzma.decompress(P))
    assert [(r[0],r[1],r[2])for r in Q['rows']]==[(r[0],r[1],r[3])for r in old['rows']]
    total=collections.Counter()
    for h,size,ss,count,sp,counts,gaps,overlap,hs in Q['rows']:
        assert not gaps and not overlap and sum(counts.values())==size
        total.update(counts)
        if Q is O:
            c,kind,sz,oldSpans,*_=atlas.pop(h)
            assert kind=='ole'and sz==size
            merged=[]
            for a,z,k,*_ in oldSpans:
                if merged and merged[-1][1]==a and merged[-1][2]==k:merged[-1][1]=z
                else:merged.append([a,z,k])
            assert digest(json.dumps(merged,separators=(',',':')).encode())==hs
    assert dict(total)==Q['totals']and sum(total.values())==n
    assert sum(r[3]for r in Q['rows'])==e and sum(r[4]for r in Q['rows'])==spans
assert not atlas
ledger=dict(p,through=2604,priorLedgerSHA256=digest(prior))
pins={'EXP2603/ledger.json':digest(prior),'EXP2603/original.json.xz':digest(previous[0]),'EXP2603/net.json.xz':digest(previous[1]),'EXP186/atlas.json.xz':'be6aab9ef850e599eabacaf6979c6bd4088c8852a4bdf23c37408a75fde1104f','reader-7fc7a2e/src/container/ole.js':'6c3c814285735dd7f6e0838137bf0092accd93fa9351f262b70d1f21f59b353f'}
print(json.dumps(dict(ledger=ledger,proposal=[],pins=pins),sort_keys=True,separators=(',',':')))
