from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import sys

S,E,F,R=map(Path,sys.argv[1:5])
prev=(Path(sys.argv[5]) if len(sys.argv)>5 else S/'EXP2395')/'ledger.json'
prev2=(Path(sys.argv[6]) if len(sys.argv)>6 else S/'EXP2392')/'ledger.json'
read=lambda p:json.loads(p.read_bytes())
A=read(prev)
B=A['offsetNamespaces']
H=sha256(R.read_bytes()).hexdigest()
assert A['through']==2395 and A['rankSHA256']==H
assert A['priorLedgerSHA256']==sha256(prev2.read_bytes()).hexdigest()
assert B['extracted']==6618183 and B['ordinaryConfig']==781199 and B['resolvedFeatures']==3689910
used=defaultdict(list)
for n,key,name in ((2181,'delta','delta-and-ledger.json'),
                   *((x,'extractedDelta','ledger.json') for x in (2283,2289,2297,2317,2329,2345,2351,2355,2361,2363,2371))):
    for h,i,j,rr in read(S/f'EXP{n}'/name)[key]:
        assert j is None
        used[h,i].extend((a,b) for a,b,*_ in rr)
for L in (read(prev2),A):
    for h,i,j,rr in L['extractedDelta']:
        assert j is None
        used[h,i].extend((a,b) for a,b,*_ in rr)
for n in (2186,2194,2198,2215,2236,2243,2250,2253,2262,2286,2294):
    for h,i,a,b,*_ in read(S/f'EXP{n}'/'proposal.json'):
        used[h,i].append((a,b))
rank={(h,i,a,b):(c,l,r,n,k) for h,i,c,a,b,l,r,n,k in read(R)['rows']
      if k in ('Config-N','Config-N-ResolvedFeatures')}
o=read(E/'original.json')
N=read(E/'net.json')
assert o['counts']['historyExactPair1']==95 and N['counts']['historyExactPair1']==177
e_scope={(x[0],x[1],x[4],x[5]):x for x in o['rows']}
r0=read(F/'original.json')
r1=read(F/'net.json')
assert r0['counts']['uniqueBoth']==54 and r0['counts']['exactIndividual']==108
assert not r0['counts']['anyPhaseCollision'] and not r1['counts']['anyPhaseCollision']
r_scope={(x['h'],x['i'],x['a'],x['z']):x for x in r0['rows'] if len(x['eligiblePairs'])==1}
proposed=defaultdict(list)
r_ends=defaultdict(set)
e_ends=defaultdict(set)

for h,i,a,b,field,blank,l,r,l0,r0name,digest in read(E/'proposal.json'):
    key=(h,i,l,r)
    q=e_scope[key]
    c,ln,rn,z,k=rank[key]
    assert k=='Config-N' and (c,ln,rn)==(q[2],l0,r0name)
    assert (ln,rn)==('feature.tail','view.declaration') and l<=q[6]<q[7]<q[8]<q[9]<r<=z
    assert blank=='outside' and q[10]==digest and len(digest)==64 and l<=a<b==a+4<=r
    t=q[11]
    assert t['historyExactPair1'] and t['uniqueHistory'] and t['nonzeroPair1'] and t['sameLightPair1']
    assert not any(t['shiftPair1']+t['shiftHistoryPair1'])
    if field=='environmentTail.savedReleaseLE32':
        assert a==q[6]+29
    else:
        assert field=='environmentTail.savedBuildDateCodeLE32' and a==q[6]+41
        b-=1
        field='environmentTail.savedBuildDateCodeLow24LE'
    assert not any(a<end and begin<b for begin,end in used[h,i])
    used[h,i].append((a,b))
    proposed[h,i].append([a,b,field,2398,'plain'])
    e_ends[key].add(a-q[6])
assert set(e_scope)==set(e_ends) and all(v=={29,41} for v in e_ends.values()) and len(e_ends)==95

rr=read(F/'proposal.json')
assert r0['proposal']==rr
for h,i,a,b,field,blank,l,r,l0,rn0,digest in rr:
    key=(h,i,l,r)
    q=r_scope[key]
    c,ln,rn,z,k=rank[key]
    assert k=='Config-N-ResolvedFeatures' and c==q['c']==9000 and (ln,rn)==(l0,rn0)
    assert (ln,rn)==('copiedNamingLink.savedSecond','parameterRelease.savedRelease')
    assert blank=='outside' and field=='pairedReleaseList.elementCountLE32'
    assert l<=a<b==a+4<=r<=z and a in (q['p']+10,q['q']+10)
    assert digest==q['rfDigest'] and len(digest)==64
    assert q['strictLeft'] and q['eligiblePairs']==[q['stored']] and q['inferredLengths']==[[x] for x in q['stored']]
    assert not any(v for u in q['shifted'] for v in u)
    assert not any(a<end and begin<b for begin,end in used[h,i])
    used[h,i].append((a,b))
    proposed[h,i].append([a,b,field,2399,'plain'])
    r_ends[key].add(a)
assert set(r_ends)==set(r_scope) and len(r_ends)==54
assert all(v=={r_scope[k]['p']+10,r_scope[k]['q']+10} for k,v in r_ends.items())
ordered=[[h,i,None,sorted(r)] for (h,i),r in sorted(proposed.items())]
n,m=[sum(b-a for _,_,_,rr in ordered for a,b,_,exp,_ in rr if exp==group) for group in (2398,2399)]
assert (n,m)==(665,432)
left={**B,'extracted':B['extracted']-n-m,'ordinaryConfig':B['ordinaryConfig']-n,'resolvedFeatures':B['resolvedFeatures']-m}
print(json.dumps(dict(through=2402,offsetNamespaces=left,extractedDelta=ordered,
                      rankSHA256=H,priorLedgerSHA256=sha256(prev.read_bytes()).hexdigest()),
                 sort_keys=True,separators=(',',':')))
