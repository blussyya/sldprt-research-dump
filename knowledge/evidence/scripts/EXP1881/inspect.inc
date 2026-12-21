const targetFields=new Set(['GEOMETRIC_OWNER.owner','GEOMETRIC_OWNER.next','GEOMETRIC_OWNER.previous','GEOMETRIC_OWNER.shared_geometry','CONE.geometric_owner','CYLINDER.geometric_owner']);
const res=fs.readFileSync(process.env.RESIDUAL);
assert.equal(sha(res),process.env.RESIDUAL_SHA);
const residual=new Map(res.toString().trimEnd().split('\n').map(s=>{
 const [h,i,j,r]=JSON.parse(s);return [key(h,i,j),r.filter(x=>targetFields.has(x[2]))];
}));
function inspect(xt,g,t,proof){
 const r=residual.get(key(proof.h,t.stream,t.frame));assert(r);
 if(!r.length)return {accepted:[],withheld:[],rings:[]};
 const N=new Map(g.nodes.map(n=>[n.index,n])),S=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const ix=g.spans.filter(s=>s.label==='node_index'),I=new Map(g.nodes.map((n,i)=>[n.index,ix[i]]));
 const ranges=new Map(g.spans.filter(s=>targetFields.has(s.label)).map(s=>[[s.start,s.end,s.label].join(':'),s]));
 assert(ix.length===g.nodes.length);
 function raw(a){
   if(a<0||a+2>xt.length)return null;
   const h=xt.readInt16BE(a);
   if(h>0)return [h-1,2];
   if(!h||a+4>xt.length)return null;
   const l=xt.readInt16BE(a+2);return l>0?[l*32767-h-1,4]:null;
 }
 function typed(n,d=0){
   const i=I.get(n.index),x=raw(i.start+d);
   return n.start+d>=0&&xt.readInt16BE(n.start+d)===n.type&&x?.[0]===n.index&&x[1]===i.end-i.start;
 }
 function refs(n,f){
   const s=n&&S.get(n.index+':'+n.name+'.'+f);
   if(!s)return [];
   assert(s.kind==='p'&&s.start>=n.start&&s.end<=n.end&&typed(n));
   let pos=s.start;const out=[];
   for(const v of (Array.isArray(n.values[f])?n.values[f]:[n.values[f]])){
     const x=raw(pos);assert(x&&x[0]===v&&pos+x[1]<=s.end);out.push([v,pos,x[1]]);pos+=x[1];
   }
   assert(pos===s.end);
   return out;
 }
 const p=(n,f)=>refs(n,f)[0]?.[0]??null;
 const to=(n,f)=>N.get(p(n,f));
 const all=new Map();
 for(const n of g.nodes)if(n.type===141){
   const x=p(n,'shared_geometry'),q=all.get(x)??[];q.push(n.index);all.set(x,q);
 }
 function backlink(o,id){
   const fields={SP_CURVE:['surface'],INTERSECTION:['surface'],BLENDED_EDGE:['surface','spine','boundary'],
     BLEND_BOUND:['blend'],SWEPT_SURF:['section'],SPUN_SURF:['profile'],TRIMMED_CURVE:['basis_curve'],OFFSET_SURF:['surface']};
   const hits=[];
   for(const f of (fields[o?.name]??[])){
     for(const [slot,[v,a,w]] of refs(o,f).entries())if(v===id)hits.push([f,slot,a,w]);
   }
   return hits.length===1?hits[0]:null;
 }
 const rings=new Map();
 function audit(id){
   if(rings.has(id))return rings.get(id);
   const n=N.get(id),members=all.get(id)??[],rows=[],seen=new Set(),head=p(n,'geometric_owner');
   let x=head,why=null;
   if(!n||!head)why='missingTypedAnchor';
   while(!why&&x&&!seen.has(x)){
     const q=N.get(x),next=to(q,'next'),prev=to(q,'previous'),owner=to(q,'owner');
     if(q?.type!==141||p(q,'shared_geometry')!==id||next?.type!==141||prev?.type!==141||
          p(next,'previous')!==x||p(prev,'next')!==x){why='nonreciprocalOrTerminal';break;}
     const b=backlink(owner,id);
     rows.push([x,owner?.index??null,owner?.name??null,b]);
     seen.add(x);x=next.index;
   }
   if(!why&&(x!==head||seen.size!==members.length||members.some(i=>!seen.has(i))))why='incompleteRing';
   if(!why&&rows.some(q=>!q[3]))why='ownerTypeOrBacklinkUnproved';
   const out={anchor:id,kind:n?.name??null,head,rows,members,why};
   rings.set(id,out);return out;
 }
 const accepted=[],withheld=[];
 for(const [a,z,k,kind] of r){
   const s=ranges.get([a,z,k].join(':'));assert(s&&s.kind===kind);
   const n=N.get(s.node),f=k.split('.')[1],v=p(n,f),id=n.type===141?p(n,'shared_geometry'):n.index;
   const pair=audit(id);
   if(pair.why||(n.type===141&&!pair.members.includes(n.index))){
     withheld.push([a,z,k,v,n.index,id,pair.why??'unprovedRosterMember']);continue;
   }
   const checks=[-4,-2,2,4].map(d=>{
     const q=raw(a+d);
     return !!(q?.[0]===v&&q[1]===z-a&&typed(n,d));
   });
   assert(!checks.some(Boolean));
   accepted.push([a,z,k,v,n.index,id,checks]);
 }
 return {accepted,withheld,rings:[...rings.values()]};
}
