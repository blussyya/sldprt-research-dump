from pathlib import Path
import sys
s,a=(Path(p).read_text() for p in sys.argv[1:])
k="            if not (sum(i*i for i in N)==sum(i*i for i in X)==1 and sum(i*j for i,j in zip(N,X))==0):"
assert s.count(k)==1
s=s.replace('out=[]; seam=[]','out=[]; seam=[]; peers=[]')
s=s.replace(k,a+k)
print(s)
print("""assert {r['fin'] for r in peers}=={150,84}
print(json.dumps(peers,sort_keys=True,separators=(',',':')))""")
