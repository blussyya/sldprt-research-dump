from pathlib import Path
import sys
p=Path(sys.argv[1])
s=p.read_text()
a='captures={}'
b="if got and 'transient' in got:captures[summary['file'],summary['fin']]=got.pop('transient')"
assert s.count(a)==s.count(b)==1
s=s.replace(a,a+'\nowners={}')
s=s.replace(b,"""if got and 'transient' in got:
                key=summary['file'],summary['fin']
                assert q[7] is not None and q[8] is not None and q[7]!=q[8]
                owners[key]=source["orderedNativeVertices"]
                captures[key]=got.pop('transient')""")
print(s)
print(Path(sys.argv[2]).read_text())
