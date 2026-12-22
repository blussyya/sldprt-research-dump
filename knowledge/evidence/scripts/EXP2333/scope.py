from pathlib import Path
import json,lzma,sys
p=Path(sys.argv[1]);h='ceefa2a99c5aeb28c172ff720675ea4dbbb0b1e1a345032af8951bfded55e35b'
def load(e,n):return json.load(lzma.open(p/f'EXP{e}'/n))
m=next(r for r in load(1448,'checked.json.xz')['rows'] if r['h']==h)
f=[r for r in load(1688,'proof.json.xz')['frames'] if r['h']==h]
a=[x for x in load(1658,'inventory.json.xz') if x['h']==h and any(v['kind']=='SPUN_SURF'for v in x['faces'])]
b=[x for x in load(1611,'proof.json.xz') if x['h']==h]
assert len(a)==len(b)==4 and all(r['nativeFaceCount']==1 and r['typedMember']==1 and r['kind']=='sheet' for r in a)
assert {r['faces'][0]['support'] for r in a}=={r['rawSurface']for r in b}
assert all(r['status']=='ring torus support' and r['radiusRepresentation']=='exact binary64' for r in b)
assert len({r['stream']for r in f})==1
print(json.dumps({'membership':m,'frames':f,'prior':a}))
