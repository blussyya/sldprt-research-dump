from pathlib import Path
import sys

p=Path(sys.argv[1]).read_text()
needle='|CMgrHdr2|'
assert p.count(needle)==1
print(p.replace(needle,'|CMgr|CMgrHdr2|'),end='')
