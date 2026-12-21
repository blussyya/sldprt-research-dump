from pathlib import Path
import sys

s, fields = (Path(v).read_text() for v in sys.argv[1:])
hook = " for(const e of g.nodes)if(e.type===16&&ptr(e,'curve')===0){"
emit = "comparisons,open,host.name==='CYLINDER'?cylinder(t,sp,host,e,f,q,F,Q):null]);"
assert s.count(hook) == s.count(emit) == 1
s = s.replace(hook, fields[fields.index('function planarTrim'):] + hook)
s = s.replace(emit, """comparisons,open,[531,542].includes(e.index)?
    (host.name==='CYLINDER'?cylinder(t,sp,host,e,f,q,F,Q):
    planarTrim(t,sp,host,F,Q)):null]);""")
print(s)
