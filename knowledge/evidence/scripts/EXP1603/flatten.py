"""Bind proposed short identifiers to their guarded full file hashes."""
import json
import sys
G=json.load(open(sys.argv[1]))
V={}
for g in G:
    for h,i,c,a,z in g['rows']:
        k=(h[:8],i,c,a)
        assert k not in V
        V[k]=(h,z)
out=[]
for h,i,c,spans in json.load(open(sys.argv[2])):
    m,e=V[h,i,c,spans[0][0]]
    for a,z,k in spans:
        assert z<=e and z-a==4
        out.append([m,i,a,z,k])
assert len(out)==272 and sum(z-a for m,i,a,z,k in out)==1088
print(json.dumps(sorted(out),separators=(',',':')))
