const residual=new Map(fs.readFileSync(process.env.RESIDUAL,'utf8').trimEnd().split('\n').map(s=>{
 const [h,i,j,r]=JSON.parse(s);return [key(h,i,j),r.filter(x=>['REGION.owner','REGION.type','SHELL.edge','SHELL.vertex'].includes(x[2]))];
}));
assert.equal(sha(fs.readFileSync(process.env.RESIDUAL)),process.env.RESIDUAL_SHA);
function inspect(xt,g,t,proof){
 const r=residual.get(key(proof.h,t.stream,t.frame));assert(r);
 const N=new Map(g.nodes.map(n=>[n.index,n])),S=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const indices=g.spans.filter(s=>s.label==='node_index'),I=new Map(g.nodes.map((n,i)=>[n.index,indices[i]]));
 const target=new Map(g.spans.filter(s=>/^(REGION|SHELL)\./.test(s.label)).map(s=>[[s.start,s.end,s.label].join(':'),s]));
 assert(indices.length===g.nodes.length);
 function raw(a){
   if(a<0||a+2>xt.length)return null;
   const l=xt.readInt16BE(a);
   if(l>0)return [l-1,2];
   if(!l||a+4>xt.length)return null;
   const q=xt.readInt16BE(a+2);return q>0?[q*32767-l-1,4]:null;
 }
 function anchor(n,d=0){
   const s=I.get(n.index),x=raw(s.start+d);
   return n.start+d>=0&&xt.readInt16BE(n.start+d)===n.type&&x?.[0]===n.index&&x[1]===s.end-s.start;
 }
 function p(n,k){
   if(!n)return null;
   const s=S.get(n.index+':'+n.name+'.'+k);
   if(!s)return null;
   const x=raw(s.start);
   assert(anchor(n)&&s.kind==='p'&&s.start>=n.start&&s.end<=n.end&&x?.[0]===n.values[k]&&x[1]===s.end-s.start);
   return x[0];
 }
 const to=(n,k)=>N.get(p(n,k));
 const nodes=k=>g.nodes.filter(n=>n.type===k);
 const allFaces=nodes(14),allRegions=nodes(19),allShells=nodes(13);
 function walk(root,tag,next,prev,want){
   let id=root;const seen=new Set();let last=0;
   while(id&&want.has(id)&&!seen.has(id)){
     const n=N.get(id);
     if(n?.type!==tag||prev&&p(n,prev)!==last)return false;
     seen.add(id);last=id;id=p(n,next);
   }
   return id===0&&seen.size===want.size;
 }
 const bodies=new Map(), shells=new Map(), regions=new Map();
 for(const b of nodes(12)){
   const eid=new Set(nodes(16).filter(q=>p(q,'owner')===b.index).map(q=>q.index));
   const vid=new Set(nodes(18).filter(q=>p(q,'owner')===b.index).map(q=>q.index));
   const rr=new Set(allRegions.filter(q=>p(q,'body')===b.index).map(q=>q.index));
   const good=walk(p(b,'region'),19,'next','previous',rr)&&
     walk(p(b,'edge'),16,'next','previous',eid)&&walk(p(b,'vertex'),18,'next','previous',vid);
   bodies.set(b.index,[good,eid.size,vid.size,rr.size]);
   for(const id of rr){
     const reg=N.get(id),ls=allShells.filter(q=>p(q,'region')===id),lsIds=new Set(ls.map(q=>q.index));
     const regOK=good&&ls.length>0&&walk(p(reg,'shell'),13,'next',null,lsIds);
     let back=0,front=0,allOK=regOK;
     for(const s of ls){
       const a=new Set(allFaces.filter(q=>p(q,'shell')===s.index).map(q=>q.index));
       const z=new Set(allFaces.filter(q=>p(q,'front_shell')===s.index).map(q=>q.index));
       const f=walk(p(s,'face'),14,'next','previous',a)&&walk(p(s,'front_face'),14,'next_front','previous_front',z);
       const direct=p(s,'body');
       const okay=regOK&&f&&(!direct||direct===b.index)&&(a.size+z.size)>0;
       shells.set(s.index,[okay,b.index,id,a.size,z.size,eid.size,vid.size]);
       back+=a.size;front+=z.size;allOK=allOK&&okay;
     }
     regions.set(id,[allOK,b.index,ls.length,back,front,b.values.body_type]);
   }
 }
 const accepted=[],refused=[],band={};
 for(const [a,z,k,x] of r){
   const s=target.get([a,z,k].join(':'));assert(s&&s.kind===x);
   const n=N.get(s.node),f=k.split('.')[1];
   const v=s.kind==='p'?p(n,f):String.fromCharCode(xt[a]);
   assert(anchor(n)&&s.start>=n.start&&s.end<=n.end&&v===n.values[f]);
   if(s.kind==='c')assert(z===a+1);
   const scope=n.type===19?regions.get(n.index):shells.get(n.index);
   const symptom=JSON.stringify([k,v,scope?.[0]??false,n.type===19?scope?.slice(2)??null:null]);
   bump(band,symptom);
   let role=null;
   if(scope?.[0]){
     if(n.type===13&&v===0)role='localShell.literalNull'+(f==='edge'?'Edge':'Vertex')+'Head';
     if(n.type===19&&f==='owner'&&v===0)role='localRegion.literalNullSeparateOwner';
     if(n.type===19&&f==='type'&&['S','V'].includes(v))role='localRegion.literalType'+v;
   }
   if(!role){refused.push([a,z,k,v,scope??null]);continue;}
   const controls=[-4,-2,2,4].map(d=>{
      const x=s.kind==='p'?raw(a+d):null, equal=s.kind==='p'?x?.[0]===v&&x[1]===z-a:xt[a+d]===xt[a];
      return !!(equal&&anchor(n,d));
   });
   assert(!controls.some(Boolean));
   accepted.push([a,z,k,v,role,n.index,scope,controls]);
 }
 return {accepted,refused,band};
}
