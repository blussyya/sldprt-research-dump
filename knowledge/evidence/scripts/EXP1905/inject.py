from pathlib import Path
import subprocess,sys
s=Path(sys.argv[1]);a=Path(sys.argv[2]);d=Path(__file__).parent
src=subprocess.check_output([sys.executable,'-B',str(a/'inject.py'),str(s)],text=True)
src=src.replace('.filter(r=>[629,1950].includes(r.code))','.filter(r=>r.code===1950)').replace('wanted.length,2','wanted.length,1')
marker='const found=[];'
body=(d/'rim.inc').read_text()
cyl=(s/'EXP1522/census.cjs').read_text().split('const out=[];\nfor(const [group,root]')[0]
src=src.replace(marker,'const gateCylinder=(()=>{\n'+cyl+'\nreturn check;})();\n'+body+'\n'+marker)
needle='return {geometry:auditGeometry(w.xt,g,N,b),source:'
assert src.count(needle)==1
src=src.replace(needle,'return {rim:checkRim(w.xt,g,N,b),geometry:auditGeometry(w.xt,g,N,b),source:')
print(src,end='')
