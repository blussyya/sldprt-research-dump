from pathlib import Path
import sys
s,a=(Path(p).read_text() for p in sys.argv[1:])
k='   codes.push({surface:'
assert s.count(k)==1
print(s.replace(k,a+k.replace('{surface','{ruling,surface')))
