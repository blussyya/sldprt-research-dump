const want=new Set(['REGION.attributes_groups']);
const rb=fs.readFileSync(process.env.RESIDUAL);
assert.equal(sha(rb),process.env.RESIDUAL_SHA);
const residual=new Map(rb.toString().trimEnd().split('\n').map(s=>{
 const [h,i,j,r]=JSON.parse(s);return [key(h,i,j),r.filter(x=>want.has(x[2]))];
}));
function inspect(xt,g,t,proof){
 const r=residual.get(key(proof.h,t.stream,t.frame));assert(r);
 if(!r.length)return {accepted:[],withheld:[],missing:[]};
 const N=new Map(g.nodes.map(n=>[n.index,n])),S=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const ix=g.spans.filter(s=>s.label==='node_index'),I=new Map(g.nodes.map((n,i)=>[n.index,ix[i]]));
 const ranges=new Map(g.spans.filter(s=>want.has(s.label)).map(s=>[[s.start,s.end,s.label].join(':'),s]));
 const inbound=new Map(), byGeo=new Map();
 for(const n of g.nodes){
   for(const x of n.pointers){
     const a=inbound.get(x.target)??[];a.push([n.index,n.name,x.field]);inbound.set(x.target,a);
   }
   if(n.type===141){const id=n.values.shared_geometry,a=byGeo.get(id)??[];a.push(n.index);byGeo.set(id,a);}
 }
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
 function ptr(n,k){
   const s=n&&S.get(n.index+':'+n.name+'.'+k);
   if(!s)return null;
   const q=raw(s.start);
   assert(s.kind==='p'&&s.start>=n.start&&s.end<=n.end&&typed(n)&&q?.[0]===s.value&&q[1]===s.end-s.start);
   return q[0];
 }
 const to=(n,k)=>N.get(ptr(n,k));

 const byOwner=new Map();
 for(const n of g.nodes)if(n.type===81){
   const owner=ptr(n,'owner'),group=byOwner.get(owner)??[];
   group.push(n.index);byOwner.set(owner,group);
 }
 const accepted=[],withheld=[];
 for(const [a,z,k,kind] of r){
   const d=ranges.get([a,z,k].join(':'));assert(d&&d.kind===kind);
   const n=N.get(d.node),head=ptr(n,'attributes_groups'),own=byOwner.get(n.index)??[];
   assert(n.type===19);
   const b=to(n,'body'),s=to(n,'shell'),scoped=b?.type===12&&s?.type===13&&ptr(s,'body')===b.index&&ptr(s,'region')===n.index;
   const seen=new Set(), steps=[];let prev=0,x=head,why=null;
   if(head===0)why=own.length?'nullWithIncomingAttribute':'nullNoIncomingAttribute';
   else if(!scoped)why='unprovedRegionShellBodyScope';
   while(!why&&x){
     const m=N.get(x),df=to(m,'definition'),id=to(df,'identifier');
     if(m?.type!==81||ptr(m,'owner')!==n.index||ptr(m,'previous')!==prev||seen.has(x)){
       why='wrongOwnerOrReciprocity';break;
     }
     if(df?.type!==80||id?.type!==79||!typed(id)||typeof id.values.string!=='string'||!id.values.string.length){why='unprovedDefinition';break;}
     seen.add(x);steps.push([m.index,df.index,id.index]);prev=x;x=ptr(m,'next');
     if(x===null)why='missingNext';
   }
   if(!why&&(seen.size!==own.length||own.some(j=>!seen.has(j))))why='unlistedSameOwner';
   const shifts=[-4,-2,2,4].map(i=>{const p=raw(a+i);return !!(p?.[0]===head&&p[1]===z-a&&typed(n,i));});
   assert(!shifts.some(Boolean));
   if(why)withheld.push([a,z,k,head,n.index,why,[own,scoped]]);
   else accepted.push([a,z,k,head,n.index,'localRegion.typedReciprocalAttributeChainHead',[b.index,s.index,steps],shifts]);
 }
 const missing=g.nodes.filter(n=>n.type===19&&!S.has(n.index+':REGION.attributes_groups')).map(n=>n.index);
 return {accepted,withheld,missing};
}
