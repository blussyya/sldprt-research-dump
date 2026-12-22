from pathlib import Path
import sys
p=Path(sys.argv[1]).read_text()
a='saved.filter(x=>x.name.endsWith("-ResolvedFeatures"))'
assert p.count(a)==1
print(p.replace(a,'saved'),end='')
