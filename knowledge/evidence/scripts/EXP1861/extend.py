from pathlib import Path
import sys
s,a=(Path(p).read_text() for p in sys.argv[1:])
k="def plane(x):"
g="        record['plane']=info"
assert s.count(k)==s.count(g)==1
s=s.replace(k,a+'\n'+k)
s=s.replace(g,g+"""
        uncertainty.append([h,f['expandedDigest'],e,pt[0],pt[5],rounding_check(y)])
""")
s=s.replace('out=[]\nfor f in json.load(sys.stdin):','out=[]; uncertainty=[]\nfor f in json.load(sys.stdin):',1)
print(s)
print("""assert len(uncertainty)==4
print(json.dumps(uncertainty,separators=(',',':')))""")
