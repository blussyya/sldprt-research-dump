from pathlib import Path
import subprocess,sys
d=Path(__file__).parent;s=Path(sys.argv[1])
base=(s/'EXP1894/read.cjs').read_text()
base=base.replace('.filter(r=>r.code<=3400)', '.filter(r=>[629,1950].includes(r.code))').replace('wanted.length,14','wanted.length,2')
gate=subprocess.check_output([sys.executable,'-B',str(s/'EXP1579/inject.py'),str(s/'EXP1572/inject.py'),str(s/'EXP1516/census.cjs'),str(s/'EXP1572/simple.cjs'),str(s/'EXP1579/check.cjs')],text=True)
gate=gate.split('const result=[];')[0]
a='const found=[];'
base=base.replace(a,"const B=require(R+'/src/brep/native'),G=require(R+'/src/geom/eval'),hash=sha;\n"+gate+'\n'+(d/'geometry.inc').read_text()+'\n'+a)
b=' return {source:w.source,encoding:w.enc,bodyCount:b.length'
assert base.count(b)==1
base=base.replace(b,b.replace('{source','{geometry:auditGeometry(w.xt,g,N,b),source'))
print(base,end='')
