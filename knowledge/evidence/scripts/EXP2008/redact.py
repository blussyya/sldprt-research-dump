import json,sys
d=json.load(open(sys.argv[1]))
d['rows']=[r[:-1] for r in d['rows']]
print(json.dumps(d,sort_keys=True,separators=(',',':')))
