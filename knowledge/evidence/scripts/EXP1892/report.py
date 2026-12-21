"""Keep WORLD translation-list membership separate from native BODY placement."""
from collections import Counter
from hashlib import sha256
import json, sys
from pathlib import Path

raw = [Path(f).read_bytes() for f in sys.argv[1:]]
ori, net = map(json.loads, raw)
assert len(ori) == 289 and len(net) == 1000
summaries = {}
proof = []
for group, rows in [('original', ori), ('net', net)]:
    stat = Counter()
    body_refs = Counter()
    for row in rows:
        stat.update(row['counts'])
        assert len({r[0] for r in row['bodySources']}) == len(row['bodySources'])
        for _, ref, target in row['bodySources']:
            body_refs['absent' if ref is None else 'literal null' if ref==0 else target or 'out of frame'] += 1
        if not row['detailed']:
            assert not row['pairs'] and not row['chain']
            continue
        witness = row['detailed']
        ids = set(row['chain'])
        assert len(ids) == len(witness) == len(row['pairs'])
        assert set(t[0] for t in witness) == ids
        positives = Counter()
        for i, opp, dup in row['pairs']:
            assert opp and i not in opp and i not in dup and not (set(opp)&set(dup))
            assert len(opp) == len(dup) + 1
            positives['translations'] += 1
            positives['unique inverse'] += len(opp)==1
            positives['immediate alternating inverse'] += (i^1) in opp
        for i, spans, flag, cls, refs in witness:
            assert cls == [True, True, 1, False, 'unit', 'literalNull'] and flag[0]==1
            assert [b-a if a is not None else None for a,b in [x or (None,None) for x in spans]] == [72,24,8,24]
            assert all(name in ('WORLD','TRANSFORM') and
                       ((name=='WORLD' and tag=='transform' and i==row['chain'][0]) or
                        (name=='TRANSFORM' and n in ids and tag in ('next','previous'))) for n,name,tag in refs)
        worlds = [(w,d['transform']) for k,w,d in row['rows'] if k==101]
        [(world,root)] = worlds
        assert world and root[0]==row['chain'][0] and root[-1]=='TRANSFORM'
        assert len(row['bodySources'])==1 and row['bodySources'][0][1:]==[0,None]
        proof.append([row['h'], row['config'], row['code'], row['streamDigest'], row['expandedDigest'],
                      world, root[1:3], row['chain'], positives, row['pairs']])
    summaries[group]={'counts':stat,'bodyRefInstance':body_refs}

assert len(proof)==9 and {r[2] for r in proof}=={9000,11000,14000,17000}
assert sum(r[8]['translations'] for r in proof)==50
assert sum(r[8]['unique inverse'] for r in proof)==10
assert sum(r[8]['immediate alternating inverse'] for r in proof)==46
assert summaries['original']['counts']=={'19:body:BODY':498,'19:frame:absent':352,'19:frame:literalNull':146,'19:shell:SHELL':498}
assert summaries['net']['bodyRefInstance']=={'literal null':1061}
assert summaries['net']['counts']['19:frame:absent']==2103
assert summaries['net']['counts']['19:frame:literalNull']==24
print(json.dumps(dict(scope=summaries,witness=proof,reportDigests=[sha256(v).hexdigest() for v in raw]),sort_keys=True,separators=(',',':')))
