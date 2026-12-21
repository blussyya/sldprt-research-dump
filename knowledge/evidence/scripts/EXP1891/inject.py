from pathlib import Path
import sys
d=Path(__file__).parent
s=sys.stdin.read()
a="  const raw=fs.readFileSync(path.join(FIX,item.sha256+'.sldprt'));"
b="  reports.push({h:item.sha256,"
c="const reports=[];"
assert all(s.count(x)==1 for x in (a,b,c))
s=s.replace(a,"  if(!['e4096411','e0bebc7d'].some(h=>item.sha256.startsWith(h)))continue;\n"+a)
s=s.replace(b,b+"rounding:rounding(xt,g,N,body),").replace(c,(d/'extract.inc').read_text()+'\n'+c)
print(s,end='')
