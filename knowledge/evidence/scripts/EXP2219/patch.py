from pathlib import Path
import sys
p=Path(sys.argv[1])/'EXP2106'
s=(p/'extract.inc').read_text()
s=s.replace("xyz:floats(C,'hvec',3*rows,'h'),limits,", """xyz:floats(C,'hvec',3*rows,'h'),limits,uv:xt.subarray(v.start,v.end).toString('hex'),valueAt:v.start,coarse:a.map(r=>r.slice(0,2)),""").replace("N:floats(pl,'normal',3,'v')","N:floats(pl,'normal',3,'v'),U:floats(pl,'x_axis',3,'v')")
print(s,end='')
