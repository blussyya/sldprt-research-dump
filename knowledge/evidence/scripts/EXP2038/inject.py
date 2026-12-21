"""Read only the targeted RF, its paired ordinary Config-N and CMgrHdr2."""
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
a='const appropriate='
i=s.index(a);j=s.index('\n',i)
s=s[:i]+r"const appropriate=/^(?:(?:Contents\/)?(?:Config-\d+(?:-ResolvedFeatures)?|CMgrHdr2)|(?:_MO_VERSION_\d+\/)?History)$/i;"+s[j:]
a=' const saved=all.filter'
i=s.index(a);j=s.index('\n',i)
s=s[:i]+""" const target=all.filter((x,i)=>wanted.get(h).has(i)&&x.name.endsWith('-ResolvedFeatures'));
 const peers=new Set(target.map(x=>x.name.slice(0,-17)));
 const saved=all.filter(x=>appropriate.test(x.name)&&(target.includes(x)||peers.has(x.name)||
     /(?:^|\\/)(?:CMgrHdr2|History)$/i.test(x.name)));"""+s[j:]
a='saved.filter(x=>x.name.endsWith("-ResolvedFeatures"))'
assert s.count(a)==1
s=s.replace(a,'saved.filter(x=>!/(?:^|\\/)History$/i.test(x.name))')
print(s,end='')
