from pathlib import Path
import json,lzma,sys
p=Path(sys.argv[1])
def load(e,n):return json.load(lzma.open(p/f'EXP{e}'/n))
inv=load(1658,'inventory.json.xz')
single=[r for r in inv if r['kind']=='sheet' and r['nativeFaceCount']==1]
a=[r for r in single if r['faces'][0]['kind']=='CONE']
assert len(a)==10 and len({r['h'] for r in a})==1
h=a[0]['h']
excluded={r['nativeBody']['index'] for r in json.loads((p/'EXP2082/inventory.json').read_text())['sheets'] if r['fileSHA256']==h}
assert not excluded&{r['body'] for r in a}
m=next(r for r in load(1448,'checked.json.xz')['rows'] if r['h']==h)
f=[r for r in load(1688,'proof.json.xz')['frames'] if r['h']==h]
counts={}
for r in single:
   j=r['faces'][0]['kind'];counts[j]=counts.get(j,0)+1
print(json.dumps({'membership':m,'frames':f,'prior':a,'singleKinds':counts}))
