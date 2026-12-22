from collections import Counter,defaultdict
import json,sys
p=json.load(open(sys.argv[1]))
assert len(p)==1178 and len({r['h'] for r in p})==1178
S=defaultdict(Counter);types=Counter();shape=Counter();co=Counter();kind=Counter();codes=Counter()
for r in p:
    g=S[r['group']]
    g['frames']+=1;g['frames with null primary pairs']+=bool(r['edges'])
    for e in r['edges']:
        g['null primary edges']+=1
        a,b=e['terms']
        co[' | '.join(sorted((a['state'],b['state'])))]+=1
        for u in (a,b):
            g['FIN terms']+=1;g[u['state']]+=1
            types[u['hostType']]+=1
            g['non-own host identity']+=u.get('actualHostIdentity') is False
            g['rational']+=u.get('rational')==1
            g['periodic']+=u.get('periodic')==1
            g['declared rational weights all positive']+=u.get('positiveWeights') is True
            g['physical tail words']+=u.get('tailSlots',0)
            if 'trimOrder' in u:g['trim '+u['trimOrder']]+=1
            for s in u.get('position',[]):g['position '+s]+=1
            shape['/'.join(str(u.get(k)) for k in ('degree','dimension','rational','periodic'))]+=1
            codes[r['code']]+=1
            kind[u['hostType']+'/'+u['state']]+=1
assert sum(z['null primary edges'] for z in S.values())==993
assert sum(z['FIN terms'] for z in S.values())==1986
print(json.dumps(dict(byGroup=S,hostKinds=types,shape=shape,edgePairs=co,saveCodeUses=codes,hostByState=kind),sort_keys=True,separators=(',',':')))
