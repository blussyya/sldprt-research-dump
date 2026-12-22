function geometry(x,g){
 assert(!g.header.littleEndian);
 const N=new Map(g.nodes.map(n=>[n.index,n])),S=new Map(g.spans.map(a=>[a.node+':'+a.label,a]));
 const known=['BODY','REGION','SHELL','FACE','LOOP','FIN','EDGE','VERTEX','POINT','LINE','PLANE','CYLINDER','CONE','SPHERE','TORUS','CIRCLE','ELLIPSE','TRIMMED_CURVE','SP_CURVE','SPUN_SURF','SWEPT_SURF','OFFSET_SURF','B_CURVE','B_SURFACE','INTERSECTION'];
 function slot(n,k){
  const s=S.get(n.index+':'+n.name+'.'+k);
  if(s)assert(n.start<=s.start&&s.end<=n.end);return s;
 }
 function ptr(n,k,s){
  const a=x.readInt16BE(s.start),v=a>0?a-1:x.readInt16BE(s.start+2)*32767-a-1;
  assert(a!==0&&s.end-s.start===(a>0?2:4)&&v===n.values[k],JSON.stringify([n.name,n.index,k,a,s.end-s.start,v,n.values[k]]));if(!v)assert(a===1);return v;
 }
 return g.nodes.filter(n=>known.includes(n.name)).map(n=>{
   const q={id:n.index,savedId:n.values.node_id??null,type:n.name,p:{},v:{},c:{},s:{}};
   for(const k of Object.keys(n.values)){
      const s=slot(n,k);if(!s)continue;
      if(s.kind==='p'&&!Array.isArray(n.values[k]))q.p[k]=ptr(n,k,s);
      if((s.kind==='f'||s.kind==='v')&&s.end-s.start<=24&&(s.end-s.start)%8===0){
         const w=[];for(let j=s.start;j<s.end;j+=8)w.push(x.subarray(j,j+8).toString('hex'));
         assert(w.length);q.v[k]=w;q.s[k]=[s.start,s.end];
      }
      if(s.kind==='c'&&s.end-s.start===1){const z=String.fromCharCode(x[s.start]);assert(z===n.values[k]);q.c[k]=z;}
   }
   if(n.name==='BODY')q.bodyType=n.values.body_type;
   return q;
 });
}
