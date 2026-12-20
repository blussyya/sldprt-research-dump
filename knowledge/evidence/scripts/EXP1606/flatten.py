"""Bind each ledger row to its exact original fixture hash."""
import json
import sys
p=json.load(open(sys.argv[1]))
H={r['h'][:8]:r['h'] for r in p['legacy']}
rows=[]
for h,i,j,rr in json.load(open(sys.argv[2])):
    assert j is None and h in H
    rows.extend([H[h],i,a,z,k]for a,z,k in rr)
assert sum(z-a for _,_,a,z,_ in rows)==148
print(json.dumps(sorted(rows),separators=(',',':')))
