from pathlib import Path
import sys,json,hashlib
S=Path(sys.argv[1]).resolve()
mode=sys.argv[2]
p=S/'EXP2112/rank.py'
source=p.read_text()
assert source.count("if name in ('Config-N-ResolvedFeatures','Config-N'):")==1
source=source.replace("if name in ('Config-N-ResolvedFeatures','Config-N'):","if name=='Definition':")
assert source.count("2093)\ndef new_delta")==1
source=source.replace("2093)\ndef new_delta","2093,2107,2110,2114,2115,2120,2122,2128,2133,2143,2144,2149,2150,2165)\ndef new_delta")
context={'__name__':'__main__'}
exec(compile(source[:source.index("totals=Counter(")],str(p),'exec'),context)
raw=context['raw']
assert sum(q[4]-q[3]for q in raw)==97031
assert hashlib.sha256(json.dumps(raw,separators=(',',':')).encode()).hexdigest()=='38ca78a33fa2181e75c40fca76a620b0f105787212e94683d97700ef9bb43164'
sel=[q for q in raw if q[5:7]==['definition.transformScale','definitionDrafting.standardClassDeclaration']]
assert len(sel)==213 and sum(q[4]-q[3]for q in sel)==10216
if mode=='rank':
 print(json.dumps(raw,separators=(',',':')))
elif mode=='scope':
 print(json.dumps(dict(rows=sel),separators=(',',':')))
else:raise ValueError(mode)
