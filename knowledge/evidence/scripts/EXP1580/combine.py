"""Merge disjoint typed header, drafting class and appearance-copy proposals."""
import json,sys
from pathlib import Path
H,A,B=(json.loads(Path(p).read_text())for p in sys.argv[1:])
D=[[r['file'],r['stream'],r['at'],r['end'],'definitionDrafting.standardClassDeclaration']
   for r in A['rows'] if r['originalOutside']]
M=[[r['file'],r['stream'],a['at'],a['end'],'definitionMaterial.configZeroAppearanceCoefficientsCopyF64']
   for r in B['rows'] for a in r['copies']]
assert len(D)==213 and sum(z-a for _,_,a,z,_ in D)==2800
assert len(M)==2 and sum(z-a for _,_,a,z,_ in M)==96
assert sum(z-a for _,_,a,z,_ in H['proposed'])==640
P=sorted(H['proposed']+D+M)
assert all((h,i)!=(x,j) or z<=a for (x,j,_,z,_),(h,i,a,_,_) in zip(P,P[1:]))
print(json.dumps(P,separators=(',',':')))
