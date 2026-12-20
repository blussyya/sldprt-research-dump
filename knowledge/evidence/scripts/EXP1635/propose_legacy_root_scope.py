"""Check the legacy Definition declarations and name against the current atlas."""
import json
from pathlib import Path
import sys

sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import coverage as atlas

data=json.loads(Path(sys.argv[2]).read_text())
row,=[r for r in data if r['scope']=='embeddedDefinition']
h=row['h'];d=h[:8];m=row['config']
assert m['words']==[0,0,0xffffffff] and row['numericDirectory']==[]
files=atlas.read(186,'atlas')
stream,=[(i,n) for i,(k,n,_) in enumerate(files[h][4]) if k=='Definition']
i,n=stream
ledger,=[r for s,j,r in atlas.read(186,'ledger') if (s,j)==(d,i)]
for e in atlas.ATLAS_DELTAS:
    for s,j,k,rs in atlas.checked(e,'delta'):
        if (s,j,k)==(d,i,None):
            ledger=atlas.merge(ledger,rs,n)
cols=[
    [m['mgr'],m['mgr']+26,'legacyDefinitionConfiguration.managerClass'],
    [m['part'],m['part']+27,'legacyDefinitionConfiguration.partClass'],
    [m['part']+27,m['at'],'legacyDefinitionConfiguration.sharedLocalTag'],
    [m['at'],m['end'],'legacyDefinitionConfiguration.countedName'],
]
for a,z,_ in cols:
    assert [k for p,q,k,*_ in ledger if p<=a<z<=q]==['outside']
print(json.dumps([[d,i,None,cols]],separators=(',',':')))
