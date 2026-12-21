from pathlib import Path
import json,lzma,sys
p=Path(sys.argv[1]);h='05187d945bc98fa90d3e42cf23a0825a17fbc311a40278d720236815e795703d'
m=next(r for r in json.load(lzma.open(p/'EXP1448/checked.json.xz'))['rows'] if r['h']==h)
old=next(r for r in json.loads((p/'EXP1894/final.json').read_bytes()) if r['h']==h)
rows=json.loads(lzma.decompress(b''.join(x.read_bytes()for x in sorted((p/'EXP1581').glob('proof.part??.xz')))))
v=next(r for r in rows if r['h']==h)
assert len(v['pass'])==6 and len(v['fail'])==7
assert old['selection']==m['sel'] and old['primary']['localBodies']==0 and len(old['frames'])==1
assert m['sel']['selected']==6 and old['frames'][0]['faceCount']==13
p0=json.loads((p/'EXP2026/inventory.json').read_bytes())
assert all(x['fileSHA256']!=h for k in ('solids','sheets','additionalSourceCases')for x in p0[k])
f=next(r for r in json.loads((p/'EXP2044/original.json').read_bytes()) if r['sha']==h)
assert f['config']==6 and f['code']==3400 and f['nativeFaceCount']==13 and f['nativeBody']==2
assert f['sourceHashes'][-2:]==[old['frames'][0]['streamDigest'],old['frames'][0]['expandedDigest']]
names=[{'class':k['classKind'],'id':k['id'],'face':[x[0] for x in k['native']]} for k in f['hits']]
assert [(v['class'],v['id'],len(v['face'])) for v in names]==[('revolution',39,11),('chamfer',43,2)]
print(json.dumps({'membership':m,'first':old['frames'][0],'prior':v,'naming':names}))
