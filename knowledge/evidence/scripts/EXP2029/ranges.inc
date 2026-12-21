function inspect(xt,g,t,proof){
 const N=new Map(g.nodes.map(n=>[n.index,n])), r=blends(xt,g,t,proof);
 const s0=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
 const cases=[];
 function corroborated(n,k){
   const f=s0.get(n.index+':'+n.name+'.'+k),v=n.values[k];
   assert(f&&f.start>=n.start&&f.end<=n.end);
   if(Array.isArray(v)){
     assert.equal(f.end-f.start,8*v.length);
     assert(v.every((x,i)=>Object.is(x,xt.readDoubleBE(f.start+8*i))));
   }else if(typeof v==='number'){
     assert(f.end-f.start===8&&Object.is(v,xt.readDoubleBE(f.start)));
   }else{
     assert(f.end-f.start===1&&v===String.fromCharCode(xt[f.start]));
   }
   return v;
 }
 function surface(n){
   if(!n)return null;
   const keys={CYLINDER:['pvec','axis','x_axis','radius'],CONE:['pvec','axis','x_axis','radius','sin_half_angle','cos_half_angle'],
               PLANE:['pvec','normal','x_axis']}[n.name];
   return [n.index,n.name,Object.fromEntries(keys?['sense',...keys].map(k=>[k,corroborated(n,k)]):[])];
 }
 for(const [a,z,k,i,,sup] of r.extras??[]){
   if(k!=='BLENDED_EDGE.range')continue;
   const b=N.get(i), spine=N.get(sup?.spine);
   assert(z-a===16&&b?.name==='BLENDED_EDGE');
   const shift=[-4,-2,2,4].map(d=>[xt.readDoubleBE(a+d),xt.readDoubleBE(a+d+8)]);
   cases.push({i,a,z,offsets:corroborated(b,'range'),type:corroborated(b,'blend_type'),
     supports:(b.values.surface??[]).map(i=>surface(N.get(i))),
     spine:spine?[spine.index,spine.name]:null,
     spineSurfaces:(spine?.name==='INTERSECTION'?spine.values.surface:[]).map(i=>surface(N.get(i))),shift,
     contexts:sup?.own??null});
 }
 return {rangeCases:cases};
}
