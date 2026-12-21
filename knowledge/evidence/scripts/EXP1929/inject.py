from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
a='samples:count,axialColumnMatches:xyz,uv:[vv.start,vv.end]'
b="""rawSource:{
    chart:xt.subarray(hs.start,hs.end).toString('hex'),params:xt.subarray(vv.start,vv.end).toString('hex'),
    carriers:[an,by.get(s[k[2]][2])].map(v=>{
      assert(v.type===51||v.type===52);
      const vals={type:v.name,index:v.index};
      for(const f of ['pvec','axis','x_axis']){
         const t=find(v,f); assert(t?.kind==='v'&&t.end-t.start===24);
         vals[f]=xt.subarray(t.start,t.end).toString('hex');
      }
      for(const f of v.type===52?['radius','sin_half_angle','cos_half_angle']:['radius']){
         const t=find(v,f); assert(t?.kind==='f'&&t.end-t.start===8);
         vals[f]=xt.subarray(t.start,t.end).toString('hex');
      }
      return vals;
    })},
samples:count,axialColumnMatches:xyz,uv:[vv.start,vv.end]"""
assert s.count(a)==1
print(s.replace(a,b))
