from pathlib import Path
import sys

s,src,local=map(Path,sys.argv[1:])
a=(s/'EXP1744/read-net.cjs').read_text()
b=(s/'EXP2273/native.inc').read_text()
b=b[:b.index(' for(const id of')]
assert b.count(' /* RAW EVALUATOR INPUT */')==1
b=b.replace(' /* RAW EVALUATOR INPUT */',' '+(s/'EXP1790/extract.inc').read_text())
c=(src/'finish.inc').read_text()
anchor=' for(const old of q.padded){'
out='    r.failedFaceSupport='
assert c.count(anchor)==c.count(out)==1
c=c.replace(anchor,(local/'witness.inc').read_text()+anchor)
c=c.replace(out,"    r.share=sharing(fin,peer,edge,f,spSupport,sp);\n"+out)
print(a[:a.index('function extract')]+b+c,end='')
