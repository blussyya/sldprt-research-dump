from pathlib import Path
import sys

s=Path(sys.argv[1]).read_text()
a=s.index(" bump(totals,'curves'")
z=s.index('\n}',a)
print(s[:a]+''' const v=b.rangeCases;
 bump(totals,'rangeCases',v.length);
 if(v.length) rows.push({h,code:q.code,config:cfg,stream:null,frame:0,
    streamDigest:sha(stream),expandedDigest:sha(bytes),rangeCases:v});'''+s[z:],end='')
