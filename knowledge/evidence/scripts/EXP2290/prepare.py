from pathlib import Path
import sys

S,D,T=map(Path,sys.argv[1:4])
P=S/'EXP2106'
src=(P/'extract.inc').read_text()
k="plane:{index:pl.index,O:floats(pl,'pvec',3,'v'),N:floats(pl,'normal',3,'v')},"
assert src.count(k)==1
src=src.replace(k,"uv:[v.start,v.end,xt.subarray(v.start,v.end).toString('hex')],coarse:a.map(x=>x.slice(0,2)),\n      "+k)
src=src.replace("N:floats(pl,'normal',3,'v')}", "N:floats(pl,'normal',3,'v'),X:floats(pl,'x_axis',3,'v')}")
(T/'extract.inc').write_text(src)
