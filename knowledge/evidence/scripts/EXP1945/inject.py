from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
k='const records=[];'
assert s.count(k)==1
print(s[:s.index(k)]+Path(sys.argv[2]).read_text(),end='')
