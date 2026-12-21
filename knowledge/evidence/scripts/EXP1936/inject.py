from pathlib import Path
import sys
s=Path(sys.argv[1]);p=Path(sys.argv[2])
q=(s/'EXP1853/chain.inc').read_text().split('function inspect(xt,g,t,proof){',1)[0]
q+='let ordinaryHistory;\n'+(p/'history.inc').read_text()
t=(s/'EXP1730/read.cjs').read_text()
i=t.index('function inspect(xt,g,t,proof){')
e=t.index('let oleLib;',i)
t=t[:i]+q+t[e:]
marker='    const data=inspect(xt,g,t,proof);'
assert t.count(marker)==1
t=t.replace(marker,"    ordinaryHistory=pp=>rosterFromHistory(archive??(oleLib??=library(R,S)).archive(raw),pp);\n"+marker)
print(t,end='')
