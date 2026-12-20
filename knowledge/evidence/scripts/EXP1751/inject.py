from pathlib import Path
import sys
src=Path(sys.argv[1]).read_text()
if sys.argv[2]=='original':
    at='if([\'PLANE\',\'CYLINDER\',\'CONE\'].includes(p?.name)){'
    torus="""if(p?.name==='TORUS'){
                for(const [key,count] of [['centre',3],['axis',3],['x_axis',3],['major_radius',1],['minor_radius',1]]){
                    const range=spans.get(p.index+':TORUS.'+key);
                    assert(range&&range.end-range.start===count*8);
                    const parsed=count===1?[p.values[key]]:p.values[key];
                    assert(parsed.every((v,j)=>Object.is(v,xt.readDoubleBE(range.start+j*8))));
                    raw[key]={at:range.start,end:range.end,word:xt.subarray(range.start,range.end).toString('hex')};
                }
              }
              """
else:
    at="if(['PLANE','CYLINDER','CONE'].includes(s.name))"
    torus="""if(s.name==='TORUS')for(const [key,count] of [['centre',3],['axis',3],['x_axis',3],['major_radius',1],['minor_radius',1]]){
          raw[key]=span(s,'TORUS.'+key);
          assert(raw[key].end-raw[key].at===count*8);
          const parsed=count===1?[s.values[key]]:s.values[key];
          assert(parsed.every((v,j)=>Object.is(v,xt.readDoubleBE(raw[key].at+8*j))));
       }
       """
assert src.count(at)==1
print(src.replace(at,torus+at))
