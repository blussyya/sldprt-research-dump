"""Re-read the four already scoped type-3 charts without relabeling their words."""
from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
a='samples:count,axialColumnMatches:xyz,uv:[vv.start,vv.end]'
b="""rawSource:{origin:xt.subarray(find(an,'pvec').start,find(an,'pvec').end).toString('hex'),
      axis:xt.subarray(find(an,'axis').start,find(an,'axis').end).toString('hex'),
      reference:xt.subarray(find(an,'x_axis').start,find(an,'x_axis').end).toString('hex'),
      chart:xt.subarray(hs.start,hs.end).toString('hex'),params:xt.subarray(vv.start,vv.end).toString('hex')},
     samples:count,axialColumnMatches:xyz,uv:[vv.start,vv.end]"""
assert s.count(a)==1
sys.stdout.write(s.replace(a,b))

