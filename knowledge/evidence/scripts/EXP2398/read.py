from pathlib import Path
import sys

s=Path(sys.argv[1]).read_text()
assert s.count('|Definition')==1
s=s.replace('|Definition',r'|(?:swXmlContents\/)?KeyWords(?:__ZLB)?')
old="saved.filter(x=>!/(?:^|\\/)History$/i.test(x.name))"
assert s.count(old)==1
s=s.replace(old,'saved')
old='[h,code,rows]'
assert s.count(old)==1
s=s.replace(old,'[h,code,rows,v.error?null:v.history.map(r=>[r.version,r.time?Date.parse(r.time)/1000:null])]')
print(s,end='')
