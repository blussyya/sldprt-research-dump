from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
extra=Path(__file__).with_name('presence.inc').read_text()
m=" for(const n of g.nodes){\n  if(n.name!=='INTERSECTION_DATA')continue;"
assert s.count(m)==1
s=s.replace(m,extra+m)
a="  values.push([q.start,q.end,n,v,uses.get(n.index)??[]]);"
assert s.count(a)==1
s=s.replace(a,a+'''
  const owners=uses.get(n.index)??[];
  if(owners.length!==1)continue;
  const own=owners[0],chart=N.get(ptr(own,'chart'));
  if(chart?.name!=='CHART'||chartUse.get(chart.index)!==1)continue;
  node(own);node(chart);
  const bound=roles(n,own,chart,q,v);
  if(bound)presence.push(bound);
''')
s=s.replace("return ranges.length?{counts:C,rows}:null;", "return ranges.length?{counts:C,rows,presence}:null;")
print(s,end='')
