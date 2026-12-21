from pathlib import Path
import subprocess,sys,json,gzip,lzma
s=Path(sys.argv[1]);b=Path(sys.argv[2]);d=Path(__file__).parent
base=subprocess.check_output([sys.executable,'-B',str(b/'make.py'),str(s),str(s/'EXP1843')],text=True).split('const reports=[];')[0]
base=base.replace("[R,S,FIX,MAN]","[R,S,FIX,MAN]")
print(base)
gate=subprocess.check_output([sys.executable,'-B',str(s/'EXP1579/inject.py'),str(s/'EXP1572/inject.py'),str(s/'EXP1516/census.cjs'),str(s/'EXP1572/simple.cjs'),str(s/'EXP1579/check.cjs')],text=True).split('const result=[];')[0]
print('const prismAndMixed=(()=>{')
print(gate)
mix=(s/'EXP1582/check.cjs').read_text()
print(mix[mix.index('function mixed('):mix.index('const result=[];')])
print('return {prism,mixed};})();')
print((d/'select.inc').read_text())
