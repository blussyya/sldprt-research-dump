import collections
import json
import sys

counts=collections.defaultdict(collections.Counter)
for file in json.load(sys.stdin):
    c=counts[file['group']]
    for face in file['rows']:
        if face['status']!='strict exact conical band':
            continue
        c['bands']+=1
        for r in face['rings']:
            eq=r['coneEquation']
            assert eq['signed'] and eq['equal']
            if eq['atSchemaOrigin']:
                c['referenceRings']+=1
                assert eq['reverse']
            else:
                c['nonReferenceRings']+=1
                assert not eq['reverse']
print(json.dumps(counts,sort_keys=True,separators=(',',':')))
