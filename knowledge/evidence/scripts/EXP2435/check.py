from collections import Counter, defaultdict
from hashlib import sha256
import json
import sys

frames = []
for r in json.load(sys.stdin):
    for f in r['frames']:
        n = f['names']
        frames.append({
            'sha256': r['h'], 'saveCode': r['code'], 'source': f['source'], 'encoding': f['encoding'],
            'expandedBytes': f['bytes'], 'expandedSha256': f['expandedDigest'],
            **{k: v for k, v in n.items() if k != 'eligible'}, 'eligiblePairs': len(n['eligible']),
        })
        if not n['eligible']:
            continue
        assert r['h'].startswith('77b81e1c') and r['code'] == 1950 and r['group']=='original'
        assert len(n['eligible']) == 190 and n['endian']=='BE'
        pairs = sorted(n['eligible'], key=lambda x: x['span'])
        assert all(a['span'][1]<=b['span'][0] for a,b in zip(pairs, pairs[1:]))
        first = sorted(v['values'][0] for v in pairs)
        assert first == list(range(190))
        owners = defaultdict(list)
        carriers = defaultdict(set)
        carrier_words = defaultdict(set)
        for v in pairs:
            owners[v['face']].append(v)
            carriers[v['values'][1]].add(v['surface'])
            carrier_words[v['surface']].add(v['values'][1])
        sizes = Counter(v['values'][1] for v in pairs)
        assert set(sizes.values()) == {1, 15}
        assert all(len(g) == 1 for g in carriers.values())
        repeated = {k for k,g in sizes.items() if g > 1}
        repeats = []
        for k in sorted(repeated):
            p = [v for v in pairs if v['values'][1] == k]
            assert len({v['face'] for v in p}) == 15
            assert len({v['surfaceType'] for v in p}) == 1
            repeats.append([p[0]['surface'],p[0]['surfaceType'],len(p)])
        duplicate = next(g for g in owners.values() if len(g) == 2)
        assert len(owners)==189 and sum(len(g)>1 for g in owners.values())==1
        assert len({v['values'][1] for v in duplicate}) == 2
        assert sum(len(x)>1 for x in carrier_words.values()) == 1
        assert len({v['definition'] for v in pairs})==1
        ids = {k: [sum(v['values'][i]==v[k] for v in pairs) for i in (0,1)]
               for k in ('face','faceId','surface','surfaceId')}
        assert all(v==[0,0] for v in ids.values())
        packed = json.dumps([v['values'] for v in pairs],separators=(',',':')).encode()
        frames[-1]['typedWords'] = {
            'bytes': sum(v['span'][1]-v['span'][0] for v in pairs),
            'integerPairDigest': sha256(packed).hexdigest(),
            'distinctFirst': len(set(first)), 'firstMinimum': min(first), 'firstMaximum': max(first),
            'distinctSecond': len(sizes), 'secondSingle': len(sizes)-len(repeated),
            'sameSecondSameCarrier': len(carriers), 'repeatsByCarrier': sorted(repeats),
            'transportOrSavedIdEquality': ids,
            'duplicateFace': duplicate[0]['face'], 'duplicateFaceCarrier':duplicate[0]['surface'],
            'duplicateFaceRows': sorted([v['span'], v['attribute']] for v in duplicate),
            'spanFaceCarrier': [[v['span'],v['face'],v['surface']] for v in pairs],
        }
assert len(frames)==13
assert sum(r['eligiblePairs']>0 for r in frames)==1
assert len({r['sha256'] for r in frames})==13
print(json.dumps({'selectedFiles':14,'completeTransmits':len(frames),'frames':frames},sort_keys=True))
