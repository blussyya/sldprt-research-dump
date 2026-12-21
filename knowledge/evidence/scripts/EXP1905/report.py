import json,sys
legacy,prior=map(lambda p:json.load(open(p)),sys.argv[1:])
n,=json.load(sys.stdin)
f,=n['frames'];d=f.pop('rim');g=f.pop('geometry')
assert [x for x in legacy if x['h']==n['h']]==[n]
assert [x for x in prior if x['h']==n['h']]==[dict(h=n['h'],code=n['code'],stream=f['streamDigest'],expanded=f['expandedDigest'],geometry=g)]
print(json.dumps(dict(h=n['h'],stream=f['streamDigest'],expanded=f['expandedDigest'],**d),separators=(',',':'),sort_keys=True))
