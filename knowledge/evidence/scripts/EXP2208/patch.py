from pathlib import Path
import sys
s,d=map(Path,sys.argv[1:]);source=s/'EXP2204/patch.py'
a=s/'EXP2192/check.py'
from subprocess import check_output
x=check_output([sys.executable,'-B',str(source),str(a)],text=True)
key='result=[]\n';assert x.count(key)==1
x=x.replace(key,"exec(compile(Path(__file__).with_name('finite.inc').read_text(), 'finite.inc', 'exec'))\n\n"+key)
key="    result.append(x|{'comparison':out,'planeEndpoints':planeEnds,"
new="    Z=directed_checks(a,b,G,bp,bs,up,us,O,N,X,Y,J,p0,out,tEdge)\n    result.append(x|{'directedChecks':Z,'edgeWordBinary64':e['edgeWord'][2],'comparison':out,'planeEndpoints':planeEnds,"
assert x.count(key)==1;print(x.replace(key,new),end='')
