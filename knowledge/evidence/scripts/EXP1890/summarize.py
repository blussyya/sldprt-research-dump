from collections import Counter,defaultdict
import json,sys
r=json.load(open(sys.argv[1]));hits=defaultdict(dict); typ={}
for h,i,j,c,row,slot,role,col,sign,turn,formula,tag,kind in r['nonExcluded']:
    k=(h,i,j,c,row,slot,role,col)
    hits[k][formula]=tag
    typ[k]=kind
assert len(hits)==252 and all(k[-1]==2*k[-3]+k[-2] for k in hits)
scope=defaultdict(Counter);pairs=defaultdict(set); controls=0
for k,fs in hits.items():
    if set(fs.values())=={'exact'}:
        controls+=1
        continue
    assert set(fs.values())=={'strict'}
    pairs[k[:4]+(k[5],)].add(k[6])
    scope[(typ[k],k[6])][tuple(sorted(fs))]+=1
print(json.dumps({'roundedDistinctWords':len(hits)-controls,'exactControlWords':controls,
    'pairsWithBothComponents':sum(len(s)==2 for s in pairs.values()),
    'modelSets':[[*k,[[sorted(s),n] for s,n in sorted(v.items())]]for k,v in sorted(scope.items())]},
    sort_keys=True,separators=(',',':')))
