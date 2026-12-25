"""Audit exact metadata word-copy relationships separately from extracted coverage."""
import sys,json,lzma,gzip,base64,collections
from pathlib import Path
from hashlib import sha256
S=Path(sys.argv[1]).resolve()
def digest(b):return sha256(b).hexdigest()
if sys.argv[2]=='--stdin':
    raw=[]
    for l in sys.stdin:
        if l.strip()=='END':break
        raw.append(l.strip())
    d=json.loads(''.join(raw));prior=base64.b64decode(d['prior'])
    P=[base64.b64decode(v)for v in d['proofs']]
    old=[base64.b64decode(v)for v in d['old']]
else:
    D=Path(sys.argv[2]).resolve();prior=(S/'EXP2619/ledger.json').read_bytes()
    P=[(D/f'{m}.json.xz').read_bytes()for m in ('original','net')]
    old=[(S/f'EXP2619/{m}.json.xz').read_bytes()for m in ('original','net')]
assert digest(prior)=='500773de343b1dffbf567e1a5ff324a0b0a6194e7d016009d2887dfd0c8f0dc3'
assert list(map(digest,P))==["d013a5a515d5354f6659d3d7752e28a60bdd7082236f9d1db7ba22541bfdf8df","d338773c2633c62cef9934e6a5341c36c830ffda6dc4eabada343dfd67286fd4"]
assert list(map(digest,old))==["3c6f0598cea7db5c96579c83eaac65bcba18728d58ad973a3ceb9b2ecf9f8c5b","a443d182196f75454e9b09a4736a4dd7fd914211f65666bcdec45fd65d9991af"]
R=(S/'EXP210/ranges.json.gz').read_bytes();assert digest(R)=='1812ca6569cbe70910ecf6e5c1894023c8cce06289b9278155310fe5cf131eed'
G={(h,i):(a,z)for h,i,rr in json.loads(gzip.decompress(R))for a,z,k in rr if k=='afterLogWordsUnknown'}
assert len(G)==384
relations=[]
for mode,p0,q0,ns,nm,np,neq,ndiff,nh,oldh,oldm in zip(('original','net'),P,old,(214,992),(170,354),(170,352),(125,333),(45,19),(214,999),(214,991),(170,352)):
    P0=json.loads(lzma.decompress(p0));Q0=json.loads(lzma.decompress(q0))
    assert P0['rows']==Q0['rows']and P0['refused']==Q0['refused']
    assert P0['counts']['historyRoleFiles']==P0['counts']['historyTailWidth22']==nh
    assert P0['counts']['Header2HistoryRoleTests']==oldh and P0['counts']['ModelHeaderHistoryRoleTests']==oldm
    assert P0['sameFile']==dict(numberedComparisons=np,sameCompleteStreamDigest=neq,sameHeaderWord=np,sameWordDifferentStream=ndiff,shiftTests=4*np)
    assert not any(P0['copyShift'].values())and len(P0['copies'])==np
    counts={(k,s):n for k,s,n in P0['wordKinds']}
    assert counts['Header2','high16Zero']==ns and counts['ModelHeader','high16Zero']==nm
    assert all(counts[k,s]==0 for k in ('Header2','ModelHeader')for s in ('firstArrayCount','secondArrayCount','firstStampUnknownU16','secondStampUnknownU16','firstWord'))
    hcounts={(k,s):n for k,s,n in P0['historyKinds']}
    assert all(n==0 for (k,s),n in hcounts.items()if not s.startswith('tail'))
    if mode=='original':assert not any(hcounts.values())and not P0['tailOffsets']
    else:
        assert hcounts['Header2','tailU16']==hcounts['Header2','tailU32']==3
        assert P0['tailOffsets']==[['Header2','tailU16',13,3],['Header2','tailU32',13,3]]
    direct={(h,i):(c,kind,n,hs,a)for h,i,c,kind,n,hs,a,W,logs,z0 in P0['rows']}
    assert len(direct)==ns+nm and all(not row[-1]for row in P0['rows'])
    for h,i,j,a,z,hs,hs0,n,n0,same,eq in P0['copies']:
        c,kind,n1,s1,e=direct[h,i];c0,k0,n2,s2,e0=direct[h,j]
        assert kind=='Header2'and k0=='ModelHeader'and same and c==c0 and (n,hs,a)==(n1,s1,e+4)and(n0,hs0,z)==(n2,s2,e0+4)
        assert eq==bool(hs==hs0 and n==n0)
        if mode=='original':
            assert G[h,i]==(e,e+8)and G[h,j]==(e0,e0+8)
            relations.append([h,c,i,a,a+4,j,z,z+4,'sameFilePostLogSecondWordOpaqueCopy',eq,hs,hs0])
assert len(relations)==170 and sum(not r[9]for r in relations)==45
p=json.loads(prior);assert p['through']==2619 and p['offsetNamespaces']['extracted']==6382376 and not p['counts']and not p['extractedDelta']
ledger=dict(p,through=2620,priorLedgerSHA256=digest(prior),counts={},extractedDelta=[])
pins={'EXP2619/ledger.json':digest(prior),'EXP210/ranges.json.gz':digest(R)}
pins.update({f'EXP2619/{m}.json.xz':digest(v)for m,v in zip(('original','net'),old)})
print(json.dumps(dict(ledger=ledger,proposal=[],pins=pins,relationships=sorted(relations)),sort_keys=True,separators=(',',':')))
