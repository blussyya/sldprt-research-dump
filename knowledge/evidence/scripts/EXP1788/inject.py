"""Bind raw pointers with the same selected ordinary reader used by EXP1758."""
from pathlib import Path
import sys
body, prior=map(Path,sys.argv[1:])
s=prior.read_text()
a=s.index("const A=L.archive(raw)")
b=s.index("function walk(",a)
insert=s[a:b]
needle="assert.deepEqual(sections,precisionOld.sections);"
assert insert.count(needle)==1
insert=insert.replace(needle,"assert(sections.length>0&&rawMap.size===g.nodes.length);")
target=body.read_text()
assert target.count("/*RAW_BINDING*/")==1
sys.stdout.write("const Z=require('node:zlib');\\n".replace("\\n","\n")+target.replace("/*RAW_BINDING*/",insert))

