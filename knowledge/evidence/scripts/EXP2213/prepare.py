from collections import Counter
import json,lzma
from pathlib import Path
import sys

s,t,d=map(Path,sys.argv[1:])
p=s/'EXP2166'
proof=json.loads(lzma.decompress((p/'proof.json.xz').read_bytes()))
from subprocess import check_output
roster={r['h']:r for r in json.loads(check_output([sys.executable,'-B',str(p/'scope.py'),str(s)]))}
out=[]
for m in proof['sources']:
    k=Counter(u['face'] for q in m['results'] if q['arc']=='halfTurn'
              for u in q['uses'] if u['type']=='PLANE')
    wanted=sorted(i for i,n in k.items() if n>=2)
    if wanted:out.append(roster[m['h']]|{'wanted':wanted})
assert len({x['h'] for x in out})==len(out) and sum(len(z['wanted']) for z in out)==34
(t/'roster.json').write_text(json.dumps(out,sort_keys=True))
x=(p/'read.cjs').read_text()
k='    result.rims=[];'
assert x.count(k)==1
(t/'read.cjs').write_text(x.replace(k,(d/'faces.inc').read_text()+'\n'+k))
