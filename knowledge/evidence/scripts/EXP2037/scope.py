from pathlib import Path
import json,lzma,sys
p=Path(sys.argv[1]); h='ef1d5cfe93f333f4a4cf27d8c2526510cff084bdcab4ba5cba8845ed69d63636'
def load(e,n):return json.load(lzma.open(p/f'EXP{e}'/n))
inv=json.loads((p/'EXP2026/inventory.json').read_bytes())
assert all(r['fileSHA256']!=h for k in ('solids','sheets','additionalSourceCases') for r in inv[k])
m=next(r for r in load(1448,'checked.json.xz')['rows'] if r['h']==h)
s=[r for r in load(1688,'proof.json.xz')['frames'] if r['h']==h]
assert len(s)==7 and all(r['stream']==0 and r['config']==0 for r in s)
c=json.loads(Path(sys.argv[2]).read_bytes())
old=[r for r in c['queue'] if r['h']==h and [q[0] for q in r['components']]==[6,6,6]]
assert [r['body'] for r in old]==[2,758,1514]
print(json.dumps({'membership':m,'frames':s,'prior':old}))
