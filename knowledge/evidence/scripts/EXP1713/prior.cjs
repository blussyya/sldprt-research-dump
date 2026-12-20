const cand=JSON.parse(fs.readFileSync(process.env.CAND));
const profile=JSON.parse(fs.readFileSync(process.env.OLD));
const W=new Map();
for(const p of profile)for(const r of p.rows){
 if(!['strict exact annular band','strict exact conical band'].includes(r.status))continue;
 const k=p.h+':'+p.config;
 if(!W.has(k))W.set(k,new Set());
 for(const e of r.rings)if(!e.hasNativeSeamVertex)W.get(k).add(e.ring);
}
const EARLY=JSON.parse(fs.readFileSync(process.env.EARLY));
const H=new Map();
for(const f of cand.frames)for(const r of f.rows){
 if(r.status!=='exact entire CIRCLE on both supports')continue;
 if(!H.has(f.h))H.set(f.h,[]);
 H.get(f.h).push({stream:f.stream,frame:f.frame,config:f.config,rawEdge:r.edge,
        digest:r.sameWordSupportPairDigest,supports:r.supports.map(x=>x.kind)});
}
const hex=x=>{assert(Number.isFinite(x));const b=Buffer.alloc(8);b.writeDoubleBE(x);return b.toString('hex');};
const w=(n,ks)=>ks.map(k=>Array.isArray(n.values[k])?n.values[k].map(hex):[hex(n.values[k])]);
const surfaceKeys={
 PLANE:['normal','pvec','x_axis'],CYLINDER:['axis','pvec','radius','x_axis'],
 CONE:['axis','cos_half_angle','pvec','radius','sin_half_angle','x_axis'],
 SPHERE:['axis','centre','radius','x_axis'],TORUS:['axis','centre','major_radius','minor_radius','x_axis']
};
const known=[];
for(const name of fs.readdirSync(ORI,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name))continue;
 const r=fs.readFileSync(path.join(ORI,name)),h=hash(r),list=H.get(h);
 if(!list)continue;H.delete(h);
 const q=proof.get(h);
 assert(q);
 const M=graph(r,q),p=M.sourceParsed,N=new Map(p.nodes.map(n=>[n.index,n])),hidden=new Set(p.hidden??[]);
 const exact=W.get(h+':'+q.sel.selected)??new Set();
 const other=new Set(EARLY.filter(x=>x.h===h&&x.config===q.sel.selected).flatMap(x=>x.rows.filter(e=>e.faces.every(s=>s.status.startsWith('exact full'))).map(e=>e.edge)));
 const matched=[];
 for(const e of p.nodes){
  if(e.name!=='EDGE'||hidden.has(e.values.owner))continue;
  const C=N.get(e.values.curve),a=N.get(e.values.fin),b=N.get(a?.values.other);
  if(C?.name!=='CIRCLE'||C.values.owner!==e.index||a?.name!=='FIN'||b?.name!=='FIN')continue;
  if(a.values.vertex||b.values.vertex||a.values.curve||b.values.curve)continue;
  const S=[a,b].map(f=>N.get(N.get(N.get(f.values.loop)?.values.face)?.values.surface));
  if(S.some(s=>!s||!surfaceKeys[s.name]))continue;
  const sv=S.map(s=>[s.name,w(s,surfaceKeys[s.name])]).sort((a,b)=>JSON.stringify(a).localeCompare(JSON.stringify(b)));
  const digest=hash(Buffer.from(JSON.stringify([w(C,['centre','normal','x_axis','radius']),sv])));
  if(list.some(x=>x.digest===digest)){
   matched.push({digest,selectedEdge:e.values.node_id,selectedRawEdge:e.index,priorBandRing:exact.has(e.values.node_id),priorExactEXP1680:other.has(e.index)});
  }
 }
 known.push({h,selectedConfig:q.sel.selected,archived:list.map(x=>({...x,exactSameWordSelected:matched.filter(m=>m.digest===x.digest)}))});
}
assert.equal(H.size,0);
console.log(JSON.stringify(known.sort((a,b)=>a.h.localeCompare(b.h))));
