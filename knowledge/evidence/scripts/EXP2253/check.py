"""Check typed named-node copies between two independently framed feature nodes."""
from hashlib import sha256
import base64,gzip,json,lzma,re,struct,sys
from collections import Counter,defaultdict
from pathlib import Path

S,rank,mode=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
sys.path.insert(0,str(S/'EXP203'))
from feature_nodes import body,candidates,features_tag
K=['feature.tail','feature.name']
A=[r for r in json.loads(rank.read_bytes())['rows'] if r[5:7]==K and r[-1]=='Config-N-ResolvedFeatures']
assert len(A)==298 and sum(r[4]-r[3] for r in A)==27140
W=defaultdict(list)
for h,i,c,a,z,_,_,n,_ in A:W[h,i].append((c,a,z,n))
if mode=='scope':
    prior=defaultdict(list)
    for h,i,j,rr in json.loads((S/'EXP2181/delta-and-ledger.json').read_bytes())['delta']:
        assert j is None
        prior[h,i].extend((a,z) for a,z,*_ in rr)
    for exp in (2186,2194,2198,2215,2236,2243,2250):
        for h,i,a,z,*_ in json.loads((S/f'EXP{exp}'/'proposal.json').read_bytes()):
            prior[h,i].append((a,z))
    assert all(z<=p or q<=a for u,rows in W.items() for _,a,z,_ in rows for p,q in prior[u])
    print(json.dumps(dict(rows=sorted(W)),separators=(',',':')))
    raise SystemExit
widths={z-a for rows in W.values() for c,a,z,n in rows}
index=defaultdict(dict)
for h,i,a,z,q,p,t,end,ident,*_ in json.load(gzip.open(S/'EXP203/ranges.json.gz')):
    assert a not in index[h,i]
    index[h,i][a]=[z,q,p,t,end,ident]
O=set(json.load(lzma.open(S/'EXP186/atlas.json.xz')))
N={r['h'] for r in json.load(lzma.open(S/'EXP1448/checked.json.xz'))['rows'] if r['group']=='net'}
C=Counter(); result=[]; seen=set()
for h,c,rows in map(json.loads,sys.stdin):
    assert h not in seen and h in (O if mode=='original' else N) and not (O&N)
    seen.add(h)
    for i,n,v in rows:
        b=base64.b64decode(v,validate=True)
        J=W.pop((h,i),[]) if mode=='original' else []
        if mode=='original' and not J:continue
        try:
            tag=features_tag(b)
            assert 0x8000<tag<0xffff
            nodes=list(candidates(b,tag))
        except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):
            nodes=[]
        F={}
        for j,(p,q,ident,_) in enumerate(nodes):
            stop=nodes[j+1][0] if j+1<len(nodes) else len(b)
            try:item,_=body(b,q,stop,c)
            except (AssertionError,ValueError,IndexError,UnicodeError,struct.error):continue
            if item:
                F[p]=[q,*item[:4],ident]
        if mode=='original':
            named=index[h,i]
            F={p:r for p,r in F.items() if r==named.get(p)}
        S0={}; T0={}
        for p,(z,q,r,t,e,k) in F.items():
            S0.setdefault(b[p:z],set()).add(p)
            T0.setdefault(b[t:e],set()).add(p)
        E={rec[-2]+12:p for p,rec in F.items()}
        P=sorted(F)
        pairs={(F[p][-2]+12,q):(p,q) for p,q in zip(P,P[1:])}
        if mode=='net':
            J=[(c,a,z,len(b)) for a,z in pairs if z-a in widths]
        for cc,a,z,L in J:
            assert c==cc and len(b)==L
            C['windows']+=1
            if a not in E or z not in F:
                C['withheldIndependentFlank']+=1
                continue
            left=E[a]
            C['bothFlanks']+=1
            C['bytes']+=z-a
            C['consecutiveAdmittedFlanks']+=(a,z) in pairs
            shift=sum(a+k in E or z+k in F for k in (-4,-2,2,4))
            C['shiftedEitherFlank']+=shift
            C['shiftTrials']+=4
            flags=Counter(); hits=[]
            for table,label in ((S0,'exactTypedNamePrefix'),(T0,'exactTyped56ByteTail')):
                for x,origins in table.items():
                    if len(x)>z-a:continue
                    flags[label+'EligibleRecords']+=len(origins)
                    p=b.find(x,a,z)
                    while p>=0:
                        flags[label]+=1
                        hits.append([label,p,p+len(x),sorted(origins),[F[v][-3] for v in sorted(origins)]])
                        flags[label+'OwnLeft']+=left in origins
                        flags[label+'OwnRight']+=z in origins
                        flags[label+'Shifted']+=sum(b[p+j:p+j+len(x)] in table for j in (-4,-2,2,4) if a<=p+j<=z-len(x))
                        p=b.find(x,p+1,z)
            C.update(flags)
            if any(flags.get(k) for k in ('exactTypedNamePrefix','exactTyped56ByteTail')):
                result.append([h,i,c,a,z,dict(flags),hits,sha256(b).hexdigest()])
if mode=='original': assert not W
print(json.dumps(dict(mode=mode,counts=dict(C),hits=sorted(result)),sort_keys=True,separators=(',',':')))
