from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
s=s.replace('Config-\\d+|CMgr|CMgrHdr2|Features(?:__ZLB)?','Config-\\d+(?:-ResolvedFeatures|-ModelHeader)?|Header2')
assert '|Header2)' in s
a='if(!code)continue;'
assert s.count(a)==1
print(s.replace(a,'if(code!==15000)continue;'),end='')
