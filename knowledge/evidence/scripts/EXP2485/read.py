from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
a='(net||wanted.get(h).has(i))&&x.name.endsWith'
assert s.count(a)==1
print(s.replace(a,'x.name.endsWith'),end='')
