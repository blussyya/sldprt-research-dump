from collections import Counter
import json,sys

data=json.load(open(sys.argv[1]))
count=Counter()
for h,i,j,digest,rows in data:
    for r in rows:
        for key,a,b,own,other,reverse,relative,controls,periodic,peer in r['slots']:
            assert b-a==16 and own and not reverse and relative==[0,0]
            assert periodic==(key.endswith('_vint')) and periodic!=peer
            count[key]+=1
            count["axisTies"]+=int(other)
            count['displacedTrials']+=sum(x is not None for x in controls)
            count['displacedMatches']+=sum(x==1 for x in controls)
assert len(data)==2 and all(n==3 for k,n in count.items() if k.endswith('int'))
print(json.dumps(dict(sorted(count.items())),separators=(',',':')))
