"""Select the fixed unmarked and explicit-member control cohorts."""
from pathlib import Path
import json,lzma,sys

S=Path(sys.argv[1])
rows=json.load(lzma.open(S/'EXP2056/proof.json.xz'))['rows']
def same_class(r):
    return (r['classLiteral'] and r['classLiteral'][0][1]=='moMBimport_c'
            and r['keywordRoles']==['Multi_CAD_Imported'] and r['config']==r['rfCfg']==0)

def group(r):
    if r['nativeFlags']['body_type'][-1]!=1:return None
    if r['member'] is None:return 'unmarked'
    if r['member']==0:return 'explicitZero'
    if r['member']==1 and same_class(r):return 'sameClassExplicitOne'

cohorts={}
for r in rows:
    k=group(r)
    if k is not None:cohorts.setdefault(k,[]).append(r)
assert {g:len(v)for g,v in cohorts.items()}=={'unmarked':16,'explicitZero':8,'sameClassExplicitOne':2}
assert all(same_class(r)for r in cohorts['unmarked'])
if len(sys.argv)>2:
    print(json.dumps(cohorts,sort_keys=True,separators=(',',':')))
else:
    print(json.dumps(dict(rows=[[h]for h in sorted({r['h']for v in cohorts.values()for r in v})]),separators=(',',':')))
