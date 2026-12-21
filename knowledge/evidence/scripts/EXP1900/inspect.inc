const want=new Set(['BLENDED_EDGE','BLEND_BOUND'].flatMap(n=>['blend_type','boundary','end','geometric_owner','range','spine','start','surface','thumb_weight','blend'].map(f=>n+'.'+f)));
const rb=fs.readFileSync(process.env.RESIDUAL);
assert.equal(sha(rb),process.env.RESIDUAL_SHA);
const residual=new Map(rb.toString().trimEnd().split('\n').map(s=>{
 const [h,i,j,r]=JSON.parse(s);return [key(h,i,j),r.filter(x=>want.has(x[2]))];
}));
function inspect(xt,g,t,proof){
 const r=residual.get(key(proof.h,t.stream,t.frame));assert(r);
 if(!r.length)return {accepted:[],withheld:[],rings:[]};
 const N=new Map(g.nodes.map(n=>[n.index,n])),S=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const ix=g.spans.filter(s=>s.label==='node_index'),I=new Map(g.nodes.map((n,i)=>[n.index,ix[i]]));
 const ranges=new Map(g.spans.filter(s=>want.has(s.label)).map(s=>[[s.start,s.end,s.label].join(':'),s]));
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

 const incoming=new Map();
 for(const m of g.nodes)for(const q of m.pointers){
   const x=incoming.get(q.target)??[];x.push([m.index,m.name,q.field]);incoming.set(q.target,x);
 }
 const accepted=[],withheld=[];
 for(const [a,z,k,kind] of r){
   const d=ranges.get([a,z,k].join(':'));assert(d&&d.kind===kind);
   const n=N.get(d.node),f=k.split('.')[1];assert(typed(n)&&a>=n.start&&z<=n.end);
   let w=null,role=null, val=null;
   const dependencies=kind==='p'?refs(n,f):[];
   const types=dependencies.map(([x])=>N.get(x)?.name??(x===0?'literalNull':'unresolved'));
   if(f==='surface'&&n.type===56&&dependencies.length===2&&dependencies[0][0]!==dependencies[1][0]){
     const support=new Set([50,51,52,53,54,59,60,67,68,124]);
     const pair=dependencies.map(([x,,],i)=>{
       const q=audit(x);return support.has(N.get(x)?.type)&&!q.why&&q.rows.some(y=>y[1]===n.index&&y[3]?.[0]===f&&y[3]?.[1]===i)?q:null;
     });
     if(pair.every(Boolean)){w=pair;role='localBlend.orderedTypedSupportPointerPair';}
   }else if(f==='spine'&&n.type===56){
     const q=audit(dependencies[0]?.[0]);if(!q.why&&q.rows.some(y=>y[1]===n.index&&y[3]?.[0]===f)){w=q;role='localBlend.typedReciprocalSpinePointer';}
   }else if(f==='geometric_owner'){
     const q=audit(n.index);if(!q.why){w=q;role='localBlend.typedReciprocalSharedGeometryRingHead';}
   }else if(f==='blend'&&n.type===59&&to(n,f)?.type===56){
     const q=audit(dependencies[0][0]);if(!q.why&&q.rows.some(y=>y[1]===n.index&&y[3]?.[0]===f)){w=q;role='localBlendBound.typedReciprocalBlendPointer';}
   }else if(f==='boundary'&&n.type===56&&dependencies.length===2&&dependencies[0][0]!==dependencies[1][0]){
     const pair=dependencies.map(([x],i)=>{const q=audit(x);
       return !q.why&&q.rows.some(y=>y[1]===n.index&&y[3]?.[0]===f&&y[3]?.[1]===i)?q:null;});
     if(pair.every(Boolean)){w=pair;role='localBlend.orderedReciprocalBoundaryPointerPair';}
   }else if(f==='boundary'&&n.type===59){
     const b=to(n,'blend'),ref=refs(b,'boundary'),v=n.values.boundary;
     val=v;
     if(b?.type===56&&ref.length===2&&ref[0][0]!==ref[1][0]){
        const ids=ref.flatMap(([i],j)=>i===n.index?[j]:[]);
        if(ids.length===1&&(v===ids[0]||v===ids[0]+1))w=['boundedCandidate',ids[0],v];
     }
   }
   const checks=[-4,-2,2,4].map(i=>typed(n,i)&&dependencies.length>0&&dependencies.every(([v,pos,width])=>{
     const x=raw(pos+i);return x?.[0]===v&&x[1]===width;}));
   assert(!checks.some(Boolean));
   if(role)accepted.push([a,z,k,dependencies.map(x=>x[0]),n.index,role,w,checks]);
   else withheld.push([a,z,k,val,n.name,types,[n.index,(incoming.get(n.index)??[]).map(x=>[x[1],x[2]]),w]]);
 }
 return {accepted,withheld};
}
