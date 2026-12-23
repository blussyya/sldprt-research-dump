from pathlib import Path
import sys

S,D=map(Path,sys.argv[1:])
base=(S/'EXP1730/read.cjs').read_text()
old=(S/'EXP2451/audit.inc').read_text()
probe=(D/'archive.inc').read_text()
i=old.index(' const hex=s=>');j=old.index(' const edgeRows=[];')
assert probe.count(' /* intervalCheck */')==1
probe=probe.replace(' /* intervalCheck */',old[i:j].replace('function inspect(e,f,other)','function checkInterval(e,f,other)'))
a=base.index('function inspect(xt,g,t,proof){');z=base.index('let oleLib;',a)
print(base[:a]+probe+base[z:],end='')
