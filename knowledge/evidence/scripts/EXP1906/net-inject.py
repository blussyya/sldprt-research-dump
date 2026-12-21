from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
s=s[:s.index('const rb=')]+s[s.index('function inspect('):]
a=s.index(' const r=residual.get(');b=s.index(' const N=',a)
s=s[:a]+""" const r=g.spans.filter(s=>want.has(s.label)).map(s=>[s.start,s.end,s.label,s.kind]);
"""+s[b:]
s=s.replace('return {accepted,withheld,missing};','return {counts:{accepted:accepted.length,withheld:withheld.length},accepted,withheld,missing};')
print(s,end='')
