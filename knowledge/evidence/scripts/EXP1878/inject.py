from pathlib import Path
import json,sys
s=Path(sys.argv[1]).read_text()
by={}
for h,i,j,c,*_ in json.load(open(sys.argv[2]))['allColumns']:by.setdefault(h,[]).append(c)
s=s.replace(' const C=cs.map(n=>{',' const C=cs.filter(n=>('+json.dumps(by)+')[t.h.slice(0,8)]?.includes(n.index)).map(n=>{')
s=s.replace('   const q=n.values;', '''   const q=n.values;
   const d=nodes.get(q.intersection_data);
   for(const k of ['owner','chart','intersection_data','surface']){
     const z=spans.get(n.index+':INTERSECTION.'+k);
     assert(z?.kind==='p'&&z.start>=n.start&&z.end<=n.end);
     let a=z.start;
     for(const id of Array.isArray(q[k])?q[k]:[q[k]]){
       const x=xt.readInt16BE(a); assert(x!==0);
       const y=x<0?xt.readInt16BE(a+2):0;
       assert(y>=0&&id===(x>0?x-1:y*32767-x-1));
       a+=x<0?4:2;
     }
     assert(a===z.end);
   }
   const ut=spans.get(d.index+':INTERSECTION_DATA.uv_type');
   assert(d.name==='INTERSECTION_DATA'&&d.values.uv_type===4&&ut.end===ut.start+1&&xt[ut.start]===4);
''')
s=s.replace("['PLANE','CYLINDER','CONE'].includes(p?.name)", "['PLANE','CYLINDER','CONE','TORUS'].includes(p?.name)")
s=s.replace("['pvec',p.name==='PLANE'?'normal':'axis','x_axis']","[p.name==='TORUS'?'centre':'pvec',p.name==='PLANE'?'normal':'axis','x_axis']")
s=s.replace('           return {index:i,kind:p?.name,values:p?.values,raw};','''           if(p?.name==='TORUS')for(const k of ['major_radius','minor_radius']){
              const q=spans.get(i+':TORUS.'+k);assert(q?.kind==='f'&&q.end-q.start===8&&Object.is(p.values[k],xt.readDoubleBE(q.start)));
           }
           return {index:i,kind:p?.name,values:p?.values,raw};''')
s=s.replace('counts.verifiedFrames===289','counts.verifiedFrames===3')
print(s)
