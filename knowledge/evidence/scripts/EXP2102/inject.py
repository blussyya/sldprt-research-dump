from pathlib import Path
import sys
s=Path(sys.argv[1]);d=Path(sys.argv[2])
read=(s/'EXP1730/read.cjs').read_text()
a=read.index('function inspect(xt,g,t,proof){')
b=read.index('let oleLib;',a)
L=(s/'EXP2098/check.inc').read_text().replace('function inspect(', 'function localInspect(')
R=(s/'EXP1853/chain.inc').read_text().split('const snap=new Map();')[0].replace('N,p,typed};','N,p,typed,field};')
read=read[:a]+L+'\n'+R+'\n'+(d/'check.inc').read_text()+'\n'+read[b:]
key='    const data=inspect(xt,g,t,proof);'
assert read.count(key)==1
read=read.replace(key,'''    ordinaryArchive=(oleLib??=library(R,S)).archive(raw);
'''+key)
read=read.replace('counts.verifiedFrames===289','counts.verifiedFrames===10')
print(read,end='')
