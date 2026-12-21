function inspect(xt,g,t,proof){
 assert(proof.h.startsWith('d2515121')&&proof.config===0&&proof.stream===0&&proof.frame===24&&
    proof.expandedDigest==='28df11f0dcdd97ced193ccfba3b92604301ea374d090fc9da42796757882ba0d');
 const N=new Map(g.nodes.map(n=>[n.index,n])),S=new Map(g.spans.map(q=>[q.node+':'+q.label,q])),
       T=g.spans.filter(q=>q.label==='node_index'),I=new Map(g.nodes.map((n,j)=>[n.index,T[j]]));
 assert(T.length===g.nodes.length);
 function dec(s,a){
   const k=xt.readInt16BE(a);
   if(k>0)return [k-1,a+2];
   const j=xt.readInt16BE(a+2);assert(k<0&&j>0&&a+4<=s.end);return [j*32767-k-1,a+4];
 }
 function raw(n,k,kind){
   const q=S.get(n.index+':'+n.name+'.'+k),i=I.get(n.index);
   assert(q?.kind===kind&&q.start>=n.start&&q.end<=n.end&&xt.readInt16BE(n.start)===n.type,n.name+'.'+k+':'+q?.kind+' vs '+kind);
   assert.deepEqual(dec(i,i.start),[n.index,i.end]);return q;
 }
 function pointers(n,k){
   const s=raw(n,k,'p'),out=[];
   for(let j=s.start;j<s.end;){const [v,t]=dec(s,j);out.push(v);j=t;}
   assert.deepEqual(out,[n.values[k]].flat());return out;
 }
 function floats(n,k,len,kind){
  const s=raw(n,k,kind),v=[n.values[k]].flat(Infinity);
  assert(v.length===len&&s.end-s.start===8*len);
  for(let i=0;i<len;i++)assert(Object.is(v[i],xt.readDoubleBE(s.start+8*i)));
  return xt.subarray(s.start,s.end).toString('hex');
 }
 const list=[];
 function ptr(n,k){return pointers(n,k)[0];}
 function get(n,k){return N.get(ptr(n,k));}
 for(const ix of [23,5734,5738,5841]){
   const e=N.get(ix);assert(e?.name==='INTERSECTION');
   const chart=get(e,'chart'),comp=get(e,'intersection_data'),[x,y]=pointers(e,'surface').map(i=>N.get(i));
   assert(chart?.name==='CHART'&&comp?.name==='INTERSECTION_DATA'&&comp.values.uv_type===4);
   const plane=[x,y].find(i=>i.name==='PLANE'),swept=[x,y].find(i=>i.name==='SWEPT_SURF');
   const M=get(swept,'section'),d=get(M,'nurbs');assert(d?.name==='NURBS_CURVE');
   assert(M.name==='B_CURVE'&&d.values.degree===5&&d.values.rational&&d.values.vertex_dim===4&&!d.values.periodic);
   const pc=get(d,'bspline_vertices'),pk=get(d,'knots'),pm=get(d,'knot_mult');
   assert(pc?.type===45&&pk?.type===128&&pm?.type===127);
   const c=floats(pc,'vertices',pc.values.vertices.length,'f'), K=floats(pk,'knots',pk.values.knots.length,'f'), count=d.values.n_vertices;
   const ms=raw(pm,'mult','n');assert(ms.end-ms.start===2*pm.values.mult.length&&pm.values.mult.every((v,i)=>v===xt.readInt16BE(ms.start+2*i)));
   const chartCount=chart.values.chart_count,X=floats(chart,'hvec',chartCount*3,'h'),uv=floats(comp,'values',chartCount*4,'f');
   const limits=['start','end'].map(k=>{
     const z=get(e,k);return z?.name==='LIMIT'?{id:z.index,type:z.values.type,xyz:floats(z,'hvec',3,'h')}:null;});
   const E=get(e,'owner');
   const attached=g.nodes.filter(n=>n.name==='EDGE'&&ptr(n,'curve')===ix).map(n=>n.index);
   let bound=null;
   if(E?.name==='EDGE'){
     const f=get(E,'fin'),o=get(f,'other'),B=get(E,'owner');
     assert(attached.length===1&&attached[0]===E.index&&B.name==='BODY'&&f?.name==='FIN'&&o?.name==='FIN'&&
            ptr(o,'other')===f.index&&ptr(f,'edge')===E.index&&ptr(o,'edge')===E.index);
     bound={edge:E.index,body:B.index,ordered:[o,f].map(v=>{
       const l=get(v,'loop'),F=get(l,'face'),S=get(F,'surface'),P=get(v,'vertex'),W=get(P,'point'),aux=get(v,'curve');
       assert(l.name==='LOOP'&&F.name==='FACE'&&S&&P.name==='VERTEX'&&W.name==='POINT'&&ptr(P,'owner')===B.index&&ptr(W,'owner')===P.index);
       assert([get(F,'shell'),get(F,'front_shell')].every(a=>a?.name==='SHELL'&&(ptr(a,'body')===B.index||ptr(get(a,'region'),'body')===B.index)));
       let j=get(l,'fin');const seen=new Set();
       while(j&&!seen.has(j.index)){seen.add(j.index);const k=get(j,'forward');assert(ptr(k,'backward')===j.index&&ptr(j,'loop')===l.index&&
         ptr(j,'vertex')===ptr(get(k,'other'),'vertex'));j=k;}
       assert(j.index===ptr(l,'fin')&&seen.has(v.index));
       return {v:P.index,point:W.index,loopFINCount:seen.size,loopVertexWalkClosed:true,fin:v.index,finSense:v.values.sense,face:F.index,loop:l.index,surface:S.index,
           surfaceKind:S.name,aux:aux?{type:aux.name,id:aux.index}:null,xyz:floats(W,'pvec',3,'v')};
     })};
     assert(bound.ordered[0].finSense==='-'&&bound.ordered[1].finSense==='+'&&
       bound.ordered[0].v!==bound.ordered[1].v);
   }
   const rawRefs=g.nodes.flatMap(n=>n.pointers.filter(r=>r.target===ix).map(p=>[n.index,n.name,p.field]));
   list.push({curve:ix,storedCurveSense:String.fromCharCode(xt[raw(e,'sense','c').start]),owners:{node:E?.index??null,kind:E?.name??null,attached,refs:rawRefs},bound,chart:chart.index,companion:comp.index,
      X,uv,limits,surfaceOrder:x.index===swept.index?0:1,plane:{id:plane.index,O:floats(plane,'pvec',3,'v'),N:floats(plane,'normal',3,'v')},
      swept:{id:swept.index,section:M.index,d:d.index,A:floats(swept,'sweep',3,'v'),scale:floats(swept,'scale',1,'f'),
         c,K,ms:pm.values.mult,degree:d.values.degree,rational:d.values.rational,count,kCount:d.values.n_knots}});
 }
 return {list};
}
