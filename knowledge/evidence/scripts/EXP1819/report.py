from collections import Counter
import json,lzma,sys
mode=sys.argv[1]
z=json.load(sys.stdin)
f=z['frames'] if mode=='original' else z
summary=Counter()
out=[]
for x in f:
    a=x['associations']
    if not a: continue
    summary.update(x['counts'])
    summary.update('octet'+str(r[2]) for r in a)
    summary.update('pointerBytes'+str(r[3]) for r in a)
    for t in x['orders']:
        summary['order'+str(t[7])]+=1
        if t[5]!=(43 if t[7]>0 else 45):summary['basisDisagrees']+=1
        if t[4]!=43:summary['negativeWrapper']+=1
    out.append([x['h'],x['stream'],x['frame'],x['streamDigest'],x['expandedDigest'],a,x['orders']])
if mode=='original':
    assert len(f)==289
    prior=json.loads(lzma.open(sys.argv[2]).read())
    p=prior['counts']
    assert summary['order1']==p['parameterOrder.CIRCLE.1']==762
    assert summary['order-1']==p['parameterOrder.CIRCLE.-1']==293
    assert not summary['basisDisagrees'] and not summary['negativeWrapper']
    k={(x['h'],x['stream'],x['frame']):(x['streamDigest'],x['expandedDigest']) for x in prior['frames']}
    assert all(k[h,s,i]==(t,d) for h,s,i,t,d,*_ in out)
print(json.dumps({'summary':dict(sorted(summary.items())),'frames':out},separators=(',',':')))
