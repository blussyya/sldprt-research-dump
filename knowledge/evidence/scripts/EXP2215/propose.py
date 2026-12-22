import json,sys
G={(h,i,a,z):(l,r)for h,i,c,a,z,l,r,n,k in json.load(open(sys.argv[1]))['rows']}
out=[]
for w in json.load(open(sys.argv[2])):
    h,i,a,z=[w[k]for k in ('h','i','a','z')]
    l,r=G.pop((h,i,a,z))
    if not (w['exact'] and not w['shifted'] and not w['wrongSide'] and len(w['types'])==1):continue
    assert w['types'][0] in (72,74) and z-a==20
    out.append([h,i,a,a+4,'topologyReference.ownedNativeLeafWordLE32','outside',a,z,l,r,w['types'][0]])
assert not G and len(out)==260
print(json.dumps(sorted(out),separators=(',',':')))
