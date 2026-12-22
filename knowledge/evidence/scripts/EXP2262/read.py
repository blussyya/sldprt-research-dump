import sys
from pathlib import Path
s=Path(sys.argv[1]).read_text()
a=r'(?:_MO_VERSION_\d+\/)?History'
assert s.count(a)==1
s=s.replace(a,r'(?:(?:Contents|swXmlContents)\/)?KeyWords(?:__ZLB)?|'+a)
a=r'/(?:^|\/)History$/.test(x.name)'
assert s.count(a)==1
s=s.replace(a,r'/(?:^|\/)(?:History|KeyWords(?:__ZLB)?)$/i.test(x.name)')
a='saved.filter(x=>x.name.endsWith("-ResolvedFeatures"))'
assert s.count(a)==1
s=s.replace(a,r'saved.filter(x=>!/(?:^|\/)History$/i.test(x.name))')
print(s,end='')
