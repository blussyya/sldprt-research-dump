from pathlib import Path
import sys
p=Path(sys.argv[1]);s=(p/'EXP1795/inspect.inc').read_text()
a=' for(const e of g.nodes)if(e.type===16'
b='comparisons,open]);'
assert s.count(a)==s.count(b)==1
s=s.replace(a,(p/'EXP1802/plane.inc').read_text()+Path(__file__).with_name('local.inc').read_text()+a)
s=s.replace(b,'comparisons,open,local(e,f,q,t,sp,face,host,F,Q)]);')
print((p/'EXP1841/tolerances.inc').read_text()+s)
