from collections import Counter,defaultdict
import hashlib,json,sys

C=Counter();shifts=Counter();own=Counter();sibling=Counter();patterns=defaultdict(set);constant=defaultdict(dict)
P=json.load(open(sys.argv[1]))['rows']
Q=json.load(sys.stdin)
out=[]
for a,b in zip(P,Q,strict=True):
 assert all(a[k]==b[k]for k in ('h','c','i','cfg','a','z','width'))
 ownUse=[r for t in b['tests'] if t['cfg']==a['cfg'] for r in t['rows']]
 w,=ownUse
 other=[r for t in b['tests'] if t['cfg']!=a['cfg'] for r in t['rows']]
 C['siblingMatches']+=bool(other)
 C['siblingDifferentPayload']+=any(r['payload']!=w['payload'] for r in other)
 C['eligibleRows']+=1
 C[w['kind']]+=1
 C['bytes']+=a['z']-a['a']
 C['wordEqualsLeftFeature']+=a['sourceEdgeControls'][2]
 assert not any(a['sourceEdgeControls'][j]for j in [0,1,3,4,5])
 bits={k:[j for j,z in enumerate(v)if z and a['gapWords'][j]>1]for k,v in (w['scores']|w['used']).items()}
 bits={k:v for k,v in bits.items()if v}
 rawHead={k:v[0]for k,v in (w['scores']|w['used']).items()}
 for k,val in rawHead.items():own[k]+=val
 for k,val in w['shifted'].items():shifts[k]+=sum(val)
 for j in other:
    for k,v in (j['scores']|j['used']).items():sibling[k]+=v[0]
 for j,k in enumerate(a['gapWords']):
    constant[a['width']].setdefault(j,Counter())[k]+=1
 patterns[a['width']].add(a['rawPattern'])
 out.append([a['h'],a['i'],a['cfg'],a['a'],a['z'],a['digest'],w['payload'],w['kind'],w['frame'],w['body'],w['face'],bits,rawHead,a['sourceEdgeControls'],
             [(q['payload'],q['kind'],q['frame'],q['body'],q['face'])for q in other]])
assert C['eligibleRows']==983 and C['bytes']==31128
for k in ('facePtr','faceNode','faceSurface','faceLoop'):
 assert own[k]==0
print(json.dumps(dict(counts=C,firstWordOwnMatches=own,firstWordShiftMatches=shifts,firstWordSiblingMatches=sibling,
  distinctGapPatterns={k:len(v)for k,v in patterns.items()},
  wordVariation={k:[len(v)for v in c.values()]for k,c in constant.items()},rows=out),sort_keys=True,separators=(',',':')))
