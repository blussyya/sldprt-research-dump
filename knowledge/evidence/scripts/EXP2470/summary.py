from collections import Counter
import json,sys
p=json.load(sys.stdin)
o={}
for g in ('original','net'):
    rows=[r for r in p['rows'] if r['group']==g]
    compared=[r for r in rows if r['state']=='compared']
    status=Counter()
    largest=[]
    for r in compared:
        for i in (0,1):
            fields=('canonical','original','extended')
            if any(k not in a.get('positions',{}) for a in r['axes'] for k in fields):
                status['missing bound']+=1
                continue
            bad=[k for k in fields if any(a['positions'][k][i][0] in ('below','above') for a in r['axes'])]
            status['outside '+','.join(bad) if bad else 'inside or boundary on all']+=1
            for j,a in enumerate(r['axes']):
                name,band=a['positions']['canonical'][i]
                if band==[-18,-17]:largest.append([r['h'],r['edge'],r['fin'],r['host'],'UV'[j],i+1,name,band])
    o[g]=dict(finUses=len(rows),parts=len({r['h'] for r in rows}),compared=len(compared),
              comparedParts=len({r['h'] for r in compared}),endpoints=status,largestCanonicalMisses=largest)
print(json.dumps(o,sort_keys=True,indent=2))
