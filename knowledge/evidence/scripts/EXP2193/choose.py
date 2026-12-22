from pathlib import Path
import json
import sys

rows=json.loads(Path(sys.argv[1]).read_bytes())
h0='60f84235'
r=[]
for q in rows:
    if not q['h'].startswith(h0):continue
    A,B=q['sides']
    if {A['kind'],B['kind']}!={'PLANE','B_SURFACE'}:continue
    P,S=(A,B) if A['kind']=='PLANE' else (B,A)
    if S['pd']==1 and not S['pp'] and not S['pr'] and not any(S['sp']):
        assert S['owned'] and P['owned'] and S['increasing'] and P['increasing']
        r.append(q['edge'])
assert r==[3562,3591,5040]
print(json.dumps(r))
