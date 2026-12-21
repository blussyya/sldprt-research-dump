import json,sys
old,oldgeo,oldrim=map(lambda p:json.load(open(p)),sys.argv[1:])
q,=json.load(sys.stdin);f,=q['frames'];face=f.pop('oppositeFace');rim=f.pop('rim');g=f.pop('geometry')
assert [r for r in old if r['h']==q['h']]==[q]
assert [r for r in oldgeo if r['h']==q['h']]==[dict(h=q['h'],code=q['code'],stream=f['streamDigest'],expanded=f['expandedDigest'],geometry=g)]
assert oldrim==dict(h=q['h'],stream=f['streamDigest'],expanded=f['expandedDigest'],**rim)
print(json.dumps(dict(h=q['h'],stream=f['streamDigest'],expanded=f['expandedDigest'],**face),separators=(',',':'),sort_keys=True))
