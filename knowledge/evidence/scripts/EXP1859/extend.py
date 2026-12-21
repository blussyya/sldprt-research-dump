from pathlib import Path
import sys
s,f,a=(Path(p).read_text() for p in sys.argv[1:])
c=" for(const e of g.nodes)if(e.type===16&&ptr(e,'curve')===0){"
j="comparisons,open,host.name==='CYLINDER'?cylinder(t,sp,host,e,f,q,F,Q):null]);"
assert s.count(c)==s.count(j)==1
s=s.replace(c,f[f.index('function planarTrim'):]+a+c)
s=s.replace(j,"""comparisons,open,[1306,1347].includes(e.index)?
       {value:host.name==='CYLINDER'?cylinder(t,sp,host,e,f,q,F,Q):
          pairedPlane(t,sp,host,e,f,q,F,Q),vertices:[ptr(q,'vertex'),ptr(f,'vertex')],
        finSenses:[f,q].map(n=>checkedSense(n))}:null]);""")
print(s)
