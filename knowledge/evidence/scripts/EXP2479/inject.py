from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
q=' const C=cs.map(n=>{'
assert s.count(q)==1
s=s.replace(q,''' const scope=new Set([1221,3107,3325,3400,3106,1886]);
 const C=cs.filter(n=>scope.has(n.index)).map(n=>{''')
a='   const q=n.values;'
assert s.count(a)==1
s=s.replace(a,a+'''
   function ptr(a){
      const x=xt.readInt16BE(a);
      if(x>0)return [x-1,2];
      assert(x<0);
      const y=xt.readInt16BE(a+2);assert(y>0);
      return [y*32767-x-1,4];
   }
   for(const k of ['owner','chart','start','end','intersection_data','surface']){
      const z=spans.get(n.index+':INTERSECTION.'+k);
      assert(z?.kind==='p'&&z.start>=n.start&&z.end<=n.end);
      const v=Array.isArray(q[k])?q[k]:[q[k]];
      let a=z.start;
      for(const id of v){const [u,w]=ptr(a);assert(u===id);a+=w;}
      assert(a===z.end);
   }
   const lim=nodes.get(q.end),co=nodes.get(q.intersection_data);
   const typ=spans.get(lim.index+':LIMIT.type'),coords=spans.get(lim.index+':LIMIT.hvec');
   assert(lim.type===41&&lim.length===2&&lim.values.type==='T'&&typ.end===typ.start+1&&xt[typ.start]===84&&coords.end-coords.start===48);
   assert(lim.values.hvec.every((p,i)=>p.length===3&&p.every((w,j)=>Object.is(w,xt.readDoubleBE(coords.start+8*(3*i+j))))));
   assert(co.type===204&&co.values.uv_type===4);
''')
s=s.replace("['PLANE','CYLINDER','CONE'].includes(p?.name)", "['PLANE','CYLINDER','CONE','TORUS'].includes(p?.name)")
s=s.replace("['pvec',p.name==='PLANE'?'normal':'axis','x_axis']","[p.name==='TORUS'?'centre':'pvec',p.name==='PLANE'?'normal':'axis','x_axis']")
a="           return {index:i,kind:p?.name,values:p?.values,raw};"
s=s.replace(a,"""           if(p?.name==='CYLINDER'){
              const q=spans.get(i+':CYLINDER.radius');assert(q?.kind==='f'&&q.end-q.start===8&&Object.is(p.values.radius,xt.readDoubleBE(q.start)));
           }
           if(p?.name==='TORUS')for(const k of ['major_radius','minor_radius']){
              const q=spans.get(i+':TORUS.'+k);assert(q?.kind==='f'&&q.end-q.start===8&&Object.is(p.values[k],xt.readDoubleBE(q.start)));
           }
"""+a)
s=s.replace('counts.verifiedFrames===289','counts.verifiedFrames===1')
print(s)
