import json,sys
p,paired=[json.load(open(n)) for n in sys.argv[1:3]]
wanted={(x[0],x[1],x[4]) for x in p['rows'] if x[-1]}
rows=[x for x in paired['rows'] if (x['h'],x['i'],x['a']) in wanted]
assert len(rows)==len(wanted)==3
print(json.dumps(dict(rows=rows),separators=(',',':')))
