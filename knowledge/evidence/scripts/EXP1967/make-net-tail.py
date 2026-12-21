from pathlib import Path
import sys

s=Path(sys.argv[1]).read_text()
a=s.index(" bump(totals,'curves'")
z=s.index('\n}',a)
s=s[:a]+""" for(const [k,count]of Object.entries(b.counts))bump(totals,k,count);
 rows.push({h,code:q.code,config:cfg,stream:null,frame:0,
    streamDigest:sha(stream),expandedDigest:sha(bytes),bytes:bytes.length,...b});"""+s[z:]
print(s,end='')
