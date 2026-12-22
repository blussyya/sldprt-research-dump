from pathlib import Path
import sys
s,t,d=map(Path,sys.argv[1:])
src=(s/'EXP1894/read.cjs').read_text().replace('r.code<=3400','r.code===1950').replace('wanted.length,14','wanted.length,1')
needle=' const rootNodes=g.nodes.filter(n=>n.type===101)'
prefix=(s/'EXP1522/census.cjs').read_text().split('const out=[];\nfor(const [group,root]')[0]
mark='const found=[];'
src=src.replace(mark,prefix+'\n'+(d/'face.inc').read_text()+'\n'+mark)
assert src.count(needle)==1
src=src.replace(needle," const planar=[15,2692,1600,17].map(id=>opposite(w.xt,g,N,b,id));\n"+needle)
mark='unresolved:miss,counts,bodyHeads,rootNodes,finOnly};'
assert src.count(mark)==1
(t/'source.cjs').write_text(src.replace(mark,'unresolved:miss,counts,bodyHeads,rootNodes,finOnly,planar};'))
