from pathlib import Path
import sys
s,f,a=(Path(p).read_text() for p in sys.argv[1:])
k=' for(const e of g.nodes)if(e.type===16'
j='comparisons,open]);'
assert s.count(k)==s.count(j)==1
s=s.replace(k,f.split('function planarTrim')[0]+a+k)
s=s.replace(j,"comparisons,open,ptr(f,'vertex')===0&&ptr(q,'vertex')===0?trimScope(f,q,t,sp,host,face,e):null]);")
print(s)
