const rest=new Map(fs.readFileSync(process.env.RESIDUAL,'utf8').trim().split('\n').map(l=>JSON.parse(l))
 .map(([h,i,j,r])=>[key(h,i,j),r]));
const applied=new Map(JSON.parse(fs.readFileSync(process.env.APPLIED)).map(([h,i,j,rs])=>[key(h,i,j),rs]));
function inspect(xt,g,t,proof){
 const k=key(proof.h,proof.stream,proof.frame),q=rest.get(k);assert(q);
 const cuts=applied.get(k)??[], N=new Map(g.nodes.map(n=>[n.index,n]));
 const S=new Map(g.spans.filter(x=>x.node!==undefined).map(x=>[x.node+':'+x.label,x]));
 const B=g.nodes.filter(e=>e.type===38),by=new Map(),a=[];
 for(const e of B){
  const n=N.get(e.values.intersection_data);if(n?.name!=='INTERSECTION_DATA')continue;
  const s=S.get(n.index+':INTERSECTION_DATA.values');if(!s)continue;
  const b=by.get(n.index)??[];b.push([e,n,s]);by.set(n.index,b);
 }
 function split(start,end){
  let r=[[start,end]];
  for(const [a,z] of cuts)r=r.flatMap(([s,t])=>a>=t||z<=s?[[s,t]]:
       [[s,Math.min(a,t)],[Math.max(s,z),t]].filter(([x,y])=>x<y));
  return r;
 }
 for(const [p,z,role,kind] of q){
  if(role!=='INTERSECTION_DATA.values')continue;
  const matches=[...by.values()].flat().filter(([e,n,s])=>s.start<=p&&z<=s.end);
  for(const [A,Z] of split(p,z)){
   if(matches.length!==1){a.push({begin:A,end:Z,reason:'noUniqueOwnedField'});continue;}
   const [[e,n,s]]=matches;
   assert.deepEqual([n.values.uv_type,N.get(e.values.chart)?.type],[xt[S.get(n.index+':INTERSECTION_DATA.uv_type').start],40]);
   const chart=N.get(e.values.chart);
   const types=e.values.surface.map(id=>N.get(id)?.name??'unresolved');
   assert(types.length===2);
   const C=S.get(chart.index+':CHART.chart_count');
   assert(C&&C.kind==='d'&&C.end-C.start===4&&xt.readInt32BE(C.start)===chart.values.chart_count);
   assert.equal(s.kind,'f');assert.equal((Z-A)%8,0);
   a.push({begin:A,end:Z,uv:n.values.uv_type,family:types,curve:e.index,companion:n.index,
           chart:chart.index,chartRows:chart.values.chart_count,fieldStart:s.start});
  }
 }
 return {remaining:a};
}
