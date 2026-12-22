from collections import Counter
import json,sys

p=json.load(open(sys.argv[1]))
assert len(p)==1178 and len({r['h'] for r in p})==1178
o=Counter(); by=Counter(); shape=Counter(); negative=Counter(); kind=Counter(); users=Counter(); codes=Counter()
for r in p:
    o[r['group']+' frames']+=1
    o['unresolved direct EDGE curve pointer uses']+=len(r['danglingCurveEdges'])
    o['frames with shared curve']+=bool(r['shared'])
    for q in r['shared']:
        by[r['group']]+=1; codes[r['code']]+=1; kind[q['kind']]+=1
        shape[q['carrierRing']['status']]+=1
        negative[q['ordinaryEdgeLinksNegative']['status']]+=1
        users[len(q['users'])]+=1
        o['shared curve groups']+=1
        o['co-target EDGE uses']+=len(q['users'])
        o['same typed BODY']+=q['sameTypedBody'] is not None
        o['complete carrier rings']+=q['carrierRing']['status']=='complete head-return ring'
        b=q['bodyRoster']
        o['complete independent native BODY EDGE chains']+=bool(b and b['status']=='null tail' and
            b['reached']==b['total'] and b['containsAllCurveUsers'] and b['rootPreviousLiteralNull'])
print(json.dumps(dict(counts=o,byGroup=by,carrierWalk=shape,ordinaryEdgeWalk=negative,
                      curveKinds=kind,usersPerCurve=users,saveCodes=codes),sort_keys=True,separators=(',',':')))
