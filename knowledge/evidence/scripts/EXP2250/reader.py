import sys
from pathlib import Path
s=Path(sys.argv[1]).read_text()
a=" const rows=saved.filter"
assert s.count(a)==1
s=s.replace(a,''' const previous=v.history.slice(0,-1).map(x=>x.version);
 const latest=v.history.at(-1)?.version??null;
'''+a).replace('JSON.stringify([h,code,rows])','JSON.stringify([h,code,rows,latest,previous])')
print(s,end='')
