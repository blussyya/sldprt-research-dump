"""Keep the bounded native name prefix and literal class only."""
import json
from pathlib import Path
import sys

base,proof = map(Path,sys.argv[1:])
sys.path.insert(0,str((base/'EXP1635').resolve()))
import coverage as atlas

q,=json.loads(proof.read_text())
h,i=q['h'],q['stream']
base_rows={(d,j):spans for d,j,spans in atlas.read(186,'ledger') if (d,j)==(h[:8],i)}
spans=base_rows[h[:8],i]
fam,size,_=atlas.read(186,'atlas')[h][4][i]
assert fam=='Config-N-ResolvedFeatures'
for exp in atlas.ATLAS_DELTAS:
    for d,j,k,delta in atlas.checked(exp,'delta'):
        if (d,j,k)==(h[:8],i,None):
            spans=atlas.merge(spans,delta,size)
head,= [s for s in q['replay'] if s['state']=='primary']
f,=[m for m in head['matches'] if m['width'][1]]
assert q['activeMember']==1 and f['width'][2] and f['type']==81 and f['shape']=='PLANE'
assert sum(m['width'][0] for m in head['matches'])==2
assert q['shiftedFrame']==[False]*4
a=q['bounded']+16
p,z=q['literal']
edits=[[a,a+8,'archivedFaceRadius.capNamePrefixI32LE',1641,'outside'],
       [p,z,'archivedFaceRadius.literalClass',1641,'outside']]
assert sum(b-a for a,b,*_ in edits)==32
for a,b,_,_,prior in edits:
    assert [k for x,y,k,*_ in spans if x<=a<b<=y]==[prior]
print(json.dumps([[h[:8],i,None,edits]],separators=(',',':')))
