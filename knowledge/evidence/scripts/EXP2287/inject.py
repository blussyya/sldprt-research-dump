from pathlib import Path
import sys

S=Path(sys.argv[1]); p=S/'EXP2079/inject.py'
raw=p.read_text()
a="if(!proof.h.startsWith('db8a97e2')||proof.frame!==0)return null;"
b="for(const i of [176,184,191,198])"
assert raw.count(a)==raw.count(b)==1
raw=raw.replace(a,"if(!proof.h.startsWith('5f8e9db3')||proof.frame!==0)return null;").replace(b,"for(const i of [76,92])")
sys.argv=[str(p),str(S/'EXP2061/raw.inc')]
exec(compile(raw,str(p),'exec'))
