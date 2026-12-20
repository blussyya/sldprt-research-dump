"""Retain the independently checked literal FIN guard."""
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
s=s.split('const out=[];\nfor(const [group,root]')[0]
s=s.replace("const targets=new Map(baseline.map(p=>[p.h,new Set(p.rows.filter(r=>r.status==='partial or multiple circular FINs').map(r=>r.face))]));\nassert.equal([...targets.values()].reduce((n,q)=>n+q.size,0),1373);","")
assert 'function check(f,M,N,F,E,V)' in s and 'const targets=' not in s
print(s)
print(Path(sys.argv[2]).read_text())
