from pathlib import Path
from subprocess import check_output
import sys
d=Path(__file__).resolve().parent
p=Path(sys.argv[1])
src=check_output([sys.executable,'-B',str(p/'EXP2018/inject.py'),str(p/'EXP2001/check.cjs')],text=True)
def once(s,t):
    global src
    assert src.count(s)==1
    src=src.replace(s,t)
once('function sector(G,r){',(d/'winding.inc').read_text()+'\nfunction sector(G,r){')
once('edges:pair.map(x=>x.summary)};', '''edges:pair.map(x=>x.summary), finiteWinding:certifyWinding(N,B,f,c,l,A,O,lines,pair,[a,b])};''')
print(src,end='')
