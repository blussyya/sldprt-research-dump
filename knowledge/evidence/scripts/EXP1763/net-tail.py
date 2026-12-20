from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
start=s.index(" bump(totals,'curves'")
end=s.index('\n}',start)
print(s[:start]+""" bump(totals,'definitions',b.counts.defs);
 bump(totals,'completeNonemptyRosters',Number(b.complete&&b.counts.defs>0));
 if(b.counts.defs)rows.push({h,code:q.code,config:cfg,stream:null,frame:0,
    streamDigest:sha(stream),expandedDigest:sha(bytes),bytes:bytes.length,...b});"""+s[end:])
