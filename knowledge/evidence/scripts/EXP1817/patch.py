from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
a='captures={}'; b='dict(transient=(vals,xyz,shape.get("precision")))'
assert s.count(a)==s.count(b)==1
s=s.replace(a,Path(sys.argv[2]).read_text()+'\n'+a+'\nrounding_rows={}')
c='def phase(shape):'
s=s.replace(c,'def phase(shape):\n    global last_rounding')
s=s.replace('    return None,result|','    if shape.get("precision"):last_rounding=rounding(shape,vals)\n    return None,result|')
k="captures[summary['file'],summary['fin']]=got.pop('transient')"
s=s.replace(k,k+";rounding_rows[summary['file'],summary['fin']]=last_rounding")
print(s)
print(Path(sys.argv[3]).read_text())
