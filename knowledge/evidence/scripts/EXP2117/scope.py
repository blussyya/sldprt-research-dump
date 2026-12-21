from pathlib import Path
import json,lzma,sys
p=Path(sys.argv[1])
def L(e,n):return json.load(lzma.open(p/f'EXP{e}'/n))['rows']
d=L(1488,'census.json.xz')
q=[r for r in d if r['supportFamilies'].get('plane/swept',0)]
assert len(d)==1214 and len(q)==6 and sum(r['supportFamilies']['plane/swept'] for r in q)==20
assert all(r['group']=='original' for r in q)
keys={r['h']:r['supportFamilies']['plane/swept'] for r in q if r['h'][:8] in ('2f121983','f666f342')}
rows=[{**r,'priorCount':keys[r['h']]}for r in L(1448,'checked.json.xz') if r['h'] in keys]
assert len(rows)==2
print(json.dumps({'rows':rows}))
