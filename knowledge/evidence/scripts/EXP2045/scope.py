import json,lzma,sys
from pathlib import Path
p=Path(sys.argv[1])
def load(e,n):return json.load(lzma.open(p/f'EXP{e}'/n))
a=load(1605,'proof.json.xz')
i=json.loads((p/'EXP2026/inventory.json').read_bytes())
m={q['h']:q for q in load(1448,'checked.json.xz')['rows']}
known={r['fileSHA256']for k in ('solids','sheets','additionalSourceCases')for r in i[k]}
c=[q for q in a if q['h']not in known and q['faceCount']==3]
assert len(c)==2 and all(q['status']=='ring not exactly placed' for q in c)
assert sorted(q['h'][:8]for q in c)==['c81ff69b','ebb542a6']
print(json.dumps([{'membership':m[q['h']],'prior':q}for q in c]))
