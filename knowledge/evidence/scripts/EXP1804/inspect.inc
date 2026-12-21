function inspect(xt,g){
 const index=g.spans.filter(s=>s.label==='node_index');
 const N=new Map(g.nodes.map((n,i)=>[n.index,index[i]])),sp=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 assert(index.length===g.nodes.length);
 const body=g.nodes.filter(n=>n.type===12);
 if(body.length!==1)return null;
 const b=body[0],i=N.get(b.index);
 function word(a){
   if(a<0||a+2>xt.length)return null;const lo=xt.readInt16BE(a);
   if(!lo)return null;if(lo>0)return [lo-1,2];
   if(a+4>xt.length)return null;const hi=xt.readInt16BE(a+2);return hi>0?[hi*32767-lo-1,4]:null;
 }
 const v=word(i.start);
 assert(v&&v[0]===b.index&&i.value===b.index&&i.end-i.start===v[1]&&xt.readInt16BE(b.start)===12);
 const keys={body_type:'u',state:'u',nom_geom_state:'u',highest_node_id:'d',lowest_node_id:'d',index_map_offset:'d'};
 const rec={},control={},counts={};
 for(const [k,t] of Object.entries(keys)){
  const s=sp.get(b.index+':BODY.'+k);
  if(!s){assert(!Object.hasOwn(b.values,k));rec[k]=null;continue;}
  assert(s.kind===t&&s.start>=b.start&&s.end<=b.end&&s.end-s.start===(t==='u'?1:4));
  const value=t==='u'?xt[s.start]:xt.readInt32BE(s.start);
  assert(value===b.values[k]);rec[k]=[s.start,s.end,value];
  bump(counts,k+'.literal.'+value);
  control[k]=[];
  for(const shift of [-4,-2,2,4]){
   const a=s.start+shift;
   if(a<b.start||a+s.end-s.start>b.end)continue;
   const p=t==='u'?xt[a]:xt.readInt32BE(a);
   const raw=i.start+shift>=0&&i.start+shift+v[1]<=xt.length?word(i.start+shift):null;
   const type=b.start+shift>=0&&b.start+shift+2<=xt.length?xt.readInt16BE(b.start+shift):null;
   control[k].push([shift,p===value,Boolean(p===value&&raw&&raw[0]===b.index&&raw[1]===v[1]&&type===12)]);
  }
 }
 const vals=[],topo=[];
 for(const n of g.nodes){
   const s=sp.get(n.index+':'+n.name+'.node_id');
   if(!s)continue;
   assert(s.kind==='d'&&s.end-s.start===4&&xt.readInt32BE(s.start)===n.values.node_id);
   if(n.values.node_id<=0)continue;
   vals.push(n.values.node_id);
   if([13,14,15,16,17,18,19,29].includes(n.type))topo.push(n.values.node_id);
 }
 const range=x=>x.length?[x.length,Math.min(...x),Math.max(...x)]:null;
 const p=sp.get(b.index+':BODY.index_map'),q=sp.get(b.index+':BODY.node_id_index_map');
 const cf={}; 
 for(const [k,s] of [['index_map',p],['node_id_index_map',q]]){
  if(!s){cf[k]=null;continue;}
  assert(s.kind==='p'&&s.end-s.start===2&&xt.readUInt16BE(s.start)===1&&s.value===0);cf[k]=s.start;
 }
 return {body:b.index,fields:rec,ids:range(vals),topo:range(topo),nullMaps:cf,counts,controls:control,
         refs:g.nodes.reduce((m,n)=>Math.max(m,n.index),0)};
}
