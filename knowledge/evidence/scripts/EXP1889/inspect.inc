const want=new Set(['TRIMMED_CURVE.geometric_owner','TRIMMED_CURVE.attributes_groups']);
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
 const curveTypes=new Set([30,31,32,38,133,134,137]);
 function direct(n){
   const o=to(n,'owner');
   if(o?.type===16&&ptr(o,'curve')===n.index&&to(o,'owner')?.type===12)return ['EDGE',o.index,ptr(o,'owner')];
   if(o?.type===17&&ptr(o,'curve')===n.index){
     const e=to(o,'edge'),q=to(o,'other');
     if(e?.type===16&&q?.type===17&&q.index!==o.index&&ptr(q,'other')===o.index&&ptr(q,'edge')===e.index&&
       [o.index,q.index].includes(ptr(e,'fin'))&&to(e,'owner')?.type===12&&o.values.sense!==q.values.sense)
       return ['FIN',o.index,ptr(e,'owner')];
   }
   if(o?.type===12&&['curve','boundary_curve'].some(k=>ptr(o,k)===n.index))return ['BODY-root',o.index,o.index];
   return null;
 }
 const chains=new Map();
 function chain(n){
   if(chains.has(n.index))return chains.get(n.index);
   let t=n, seen=new Set();
   while(t&&curveTypes.has(t.type)&&!seen.has(t.index)){
     seen.add(t.index);const x=ptr(t,'previous');
     if(x===0)break;
     const q=N.get(x);
     if(!q||ptr(q,'next')!==t.index)return null;
     t=q;
   }
   if(!t||ptr(t,'previous')!==0)return null;
   const set=new Set(),members=[];let body=null,anchors=0,last=0,valid=true;
   while(t&&curveTypes.has(t.type)&&!set.has(t.index)){
     if(ptr(t,'previous')!==last){valid=false;break;}
     const o=to(t,'owner'),hook=direct(t),b=hook?.[2]??(o?.type===12?o.index:null);
     if(!b||body!==null&&b!==body){valid=false;break;}
     body=b;if(hook)anchors++;
     members.push(t.index);set.add(t.index);last=t.index;
     const y=ptr(t,'next');if(y===0)break;t=N.get(y);
   }
   const value=valid&&t&&ptr(t,'next')===0&&anchors&&set.has(n.index)?[body,members]:null;
   for(const x of members)chains.set(x,value);
   return value;
 }
 const byAttribute=new Map();
 for(const n of g.nodes)if(n.name==='ATTRIBUTE'){
   const owner=ptr(n,'owner'), a=byAttribute.get(owner)??[];
   a.push(n.index);byAttribute.set(owner,a);
 }
 const accepted=[],withheld=[];
 for(const [a,z,k,kind] of r){
   const p0=ranges.get([a,z,k].join(':'));assert(p0&&p0.kind===kind);
   const n=N.get(p0.node),f=k.split('.')[1],v=ptr(n,f),target=N.get(v);
   const users=(f==='geometric_owner'?byGeo:byAttribute).get(n.index)??[];
   const d=direct(n), c=d?null:chain(n);
   const incoming=(inbound.get(n.index)??[]).filter(x=>x[1]==='GEOMETRIC_OWNER'||x[1]==='ATTRIBUTE');
   const status=v===0?(users.length?'literalNullWithTypedIncoming':'literalNullNoMatchingIncoming'):'nonnullRequiresChain';
   const shifts=[-4,-2,2,4].map(d=>{
     const x=raw(a+d);return [x?.[0]===v&&x[1]===z-a,!!(x?.[0]===v&&x[1]===z-a&&typed(n,d))];
   });
   assert(!shifts.some(q=>q[1]));
   withheld.push([a,z,k,v,n.index,target?.name??null,[status,users,incoming,d?.[0]??(c?'BODY-list':null),shifts]]);
 }
 const missing=[...N.values()].filter(n=>n.name==='TRIMMED_CURVE').flatMap(n=>[...want].filter(k=>!S.has(n.index+':'+k)).map(k=>[n.index,k]));
 return {accepted,withheld,missing};
}
