from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
inc=Path(sys.argv[2]).read_text()
if sys.argv[3]=='original':
    start=s.index('function inspect(xt,g,t,proof){')
    end=s.index('let oleLib;',start)
    s=s[:start]+inc+s[end:]
    a='    const data=inspect(xt,g,t,proof);'
    assert s.count(a)==1
    s=s.replace('  const o=M.isOLE2(raw)',"""  const curr=scopeHasCharts(h)?selection(raw,h):null;
  const o=M.isOLE2(raw)""",1)
    assert s.count('const curr=scopeHasCharts(h)')==1
    s=s.replace(a,'    const data=inspect(xt,g,t,proof,curr);')
    s=s.replace('let oleLib;',"""const chartFiles=new Set([...chartRoster.values()].map(x=>x.h));
const scopeHasCharts=h=>chartFiles.has(h);
let oleLib;""")
else:
    tail=Path(sys.argv[4]).read_text()
    start=tail.index(" bump(totals,'curves'")
    end=tail.index('\n}',start)
    tail=tail[:start]+""" if(b){bump(totals,'admittedCompactCharts',b.records.length);
  rows.push({h,code:q.code,config:cfg,stream:null,frame:0,
    streamDigest:sha(stream),expandedDigest:sha(bytes),bytes:bytes.length,...b});}"""+tail[end:]
    s=s[:s.index('function extract(xt,g){')]+inc+tail
print(s)
