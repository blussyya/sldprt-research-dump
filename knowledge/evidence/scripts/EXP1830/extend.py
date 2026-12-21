from pathlib import Path
import sys
src,inc=map(Path,sys.argv[1:])
s=src.read_text()
k="            peers.append(record)"
assert s.count(k)==1
print(s.replace('peers=[]','peers=[]; rounding=[]').replace(k,k+'\n'+inc.read_text()))
print("""assert len(rounding)==2
print(json.dumps(rounding,sort_keys=True,separators=(',',':')))""")
