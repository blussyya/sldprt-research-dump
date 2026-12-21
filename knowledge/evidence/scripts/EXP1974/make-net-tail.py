from pathlib import Path
import sys

s=Path(sys.argv[1]).read_text()
a=s.index(" bump(totals,'curves'")
b=s.index('\n}',a)
print(s[:a]+""" const curves=b.curves.checked??[],blends=b.blends.extras??[];
 bump(totals,'curveNullChecks',curves.length);
 bump(totals,'blendFieldChecks',blends.length);
 if(curves.length||blends.length)
     rows.push({h,code:q.code,config:cfg,stream:null,frame:0,
       streamDigest:sha(stream),expandedDigest:sha(bytes),bytes:bytes.length,curves,blends});"""+s[b:])
