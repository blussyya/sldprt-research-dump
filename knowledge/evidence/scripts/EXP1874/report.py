from collections import Counter
import json,lzma,sys
A=json.load(sys.stdin)
B=json.load(lzma.open(sys.argv[1]))
old={(q['h'],q['config'],q['expandedDigest']):q for q in B}
counts=Counter();types=Counter();neg=Counter()
def k(q):
    return tuple(q[x] for x in ('h','config','expandedDigest'))
for f in A:
    oldFrame=old.pop(k(f),None)
    if oldFrame is None:
        assert f['native']==[0,0,0] and not f['accepted'] and not f['refused']
        counts['bodylessControl','absent','noBodyRoster']+=1
        continue
    assert f['code']==oldFrame['code']
    assert f['native'][0]==len(oldFrame['rows'])
    rt=Counter();S=Counter()
    for a,z,slot,v,role,i,scope,shifts in f['accepted']:
        assert not any(shifts)
        counts[slot,'accepted',str(v) if slot=='REGION.type' else 'literalNull']+=1
        if slot=='REGION.type':
            rt[scope[1],v]+=1
            types[str(v),scope[-1],bool(scope[3]),bool(scope[4])]+=1
        if slot=='SHELL.edge':S[scope[1]]+=1
    for a,z,slot,v,scope,dst,i in f['refused']:
        reason='unprovedOwnedRoster' if not scope or not scope[0] else 'unprovedStoredValue'
        neg[slot,str(v) if not dst else dst,reason]+=1
        counts[slot,'refused',str(v) if not dst else dst]+=1
    for slot,n in f['absent'].items():counts[slot,'absent','omitted']+=n
    for x in oldFrame['rows']:
        assert S[x['body']]<=x['shells']
        assert all(n<=Counter(x['regionTypes'])[v] for (body,v),n in rt.items() if body==x['body'])
assert len(A)==1000 and not old
print(json.dumps(dict(frames=A,counts=[[*k,n] for k,n in sorted(counts.items())],
    types=[[*k,n] for k,n in sorted(types.items())],negatives=[[*k,n] for k,n in sorted(neg.items())]),separators=(',',':')))
