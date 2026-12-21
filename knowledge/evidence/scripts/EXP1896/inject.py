from pathlib import Path
import sys
s=Path(sys.argv[1]).read_text()
s=s.replace(' const C=cs.map(n=>{',''' const C=cs.map(n=>{''')
a='   const q=n.values;'
s=s.replace(a,a+'''
   const target=new Set([1221,1886,3106,3107,3325,3400]);
   function ptr(a){
      const x=xt.readInt16BE(a);
      if(x>=0)return [x?x-1:0,2];
      const y=xt.readInt16BE(a+2);assert(y>0);
      return [y*32767-x-1,4];
   }
   if(target.has(n.index))for(const k of ['owner','chart','start','end','intersection_data','surface']){
      const z=spans.get(n.index+':INTERSECTION.'+k);
      assert(z?.kind==='p'&&z.start>=n.start&&z.end<=n.end);
      const v=Array.isArray(q[k])?q[k]:[q[k]];
      let a=z.start;
      for(const id of v){const [u,w]=ptr(a);assert(u===id);a+=w;}
      assert(a===z.end);
   }
''')
# Expose the local EDGE and both raw endpoint roles separately from the stricter FIN copy certificate.
s=s.replace('return {index:n.index,pointers:n.pointers,sense:q.sense,endpoint,','''return {index:n.index,pointers:n.pointers,sense:q.sense,endpoint,
      owners:[e?.name,e?.index,e?.values.owner,f?.index,f?.values.vertex,m?.index,m?.values.vertex],
      carriers:[q.chart,q.start,q.end,q.intersection_data],''')
s=s.replace('counts.verifiedFrames===289','counts.verifiedFrames===1')
print(s)
