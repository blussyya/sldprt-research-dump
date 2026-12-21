import json,sys
old={r['h']:r for r in json.load(open(sys.argv[1]))}
out=[]
for r in json.load(sys.stdin):
    f,=r['frames'];g=f.pop('geometry')
    assert r==old[r['h']]
    out.append(dict(h=r['h'],code=r['code'],stream=f['streamDigest'],expanded=f['expandedDigest'],geometry=g))
assert len(out)==2
print(json.dumps(out,separators=(',',':'),sort_keys=True))
