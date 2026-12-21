function inspect(xt,g,t,proof){
 const assertions=new Map(g.edits.map(e=>[e.type,e.fields]));
 const indexed=g.spans.filter(s=>s.label==='node_index');
 assert.equal(indexed.length,g.nodes.length);
 const fields=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
 const nodes=new Map(g.nodes.map((n,i)=>[n.index,[n,indexed[i]]]));
 const read=p=>{
   if(p<0||p+2>xt.length)return null;
   const a=xt.readInt16BE(p);
   if(a>0)return [a-1,2];
   if(!a||p+4>xt.length)return null;
   const b=xt.readInt16BE(p+2);
   return b>0?[b*32767-a-1,4]:null;
 };
 const typed=x=>{
   if(!x)return false;
   const [n,q]=x,p=read(q.start);
   return xt.readInt16BE(n.start)===n.type&&p?.[0]===n.index&&p[1]===q.end-q.start&&q.end<=n.end;
 };
 const peek=(x,k)=>{
   if(!typed(x))return null;
   const [n,j]=x,p=fields.get(n.index+':'+n.name+'.'+k);
   const d=assertions.get(n.type)?.filter(x=>x.name===k)??[];
   if(d.length!==1||d[0].kind!=='p'||d[0].count!==1||p?.kind!=='p'||p.start<j.end||p.end>n.end)return null;
   const q=read(p.start);
   if(q?.[0]!==n.values[k]||q[1]!==p.end-p.start)return null;
   return [p.start,p.end,q[0]];
 };
 const defs=new Map(),indegree=new Map(),counts={};
 const counter=(k,n=1)=>bump(counts,k,n);
 for(const [id,x] of nodes){
   const [n,j]=x;
   if(n.type!==80)continue;
   counter('definitions');
   const f=peek(x,'next'),p=peek(x,'identifier'),idRef=p&&nodes.get(p[2]);
   if(!f||!p||f[0]!==j.end||f[1]!==p[0]||idRef?.[0].type!==79||!typed(idRef)){
     counter('refusedDefinition');continue;
   }
   const s=fields.get(idRef[0].index+':ATT_DEF_ID.string');
   if(!s||s.end-s.start!==idRef[0].length||s.start<idRef[1].end||s.end>idRef[0].end){
     counter('refusedIdentifier');continue;
   }
   defs.set(id,{x,f});
   if(f[2])indegree.set(f[2],(indegree.get(f[2])??0)+1);
 }
 const rooted=new Set(),worlds=[...nodes.values()].filter(x=>x[0].type===101);
 const worldRoot=worlds.length===1?peek(worlds[0],'attrib_def'):null;
 function walk(id){
   const group=new Set();
   while(id&&defs.has(id)&&!group.has(id)){
     if((indegree.get(id)??0)>1)return ['shared',group];
     group.add(id);id=defs.get(id).f[2];
   }
   return [!id?'terminal':group.has(id)?'cycle':nodes.has(id)?'wrongOrRefusedType':'unresolved',group];
 }
 const path=worldRoot?walk(worldRoot[2]):null;
 if(path?.[0]==='terminal')for(const id of path[1])rooted.add(id);
 const rows=[];
 for(const [id,{x,f:[a,z,next]}]of defs){
   const [n,j]=x;
   const [chain,visited]=walk(id);
   const k=next===0?'null':defs.has(next)?'typed':nodes.has(next)?'wrongOrRefusedType':'unresolved';
   counter(k);counter('width'+(z-a));counter('path:'+chain);
   const incoming=indegree.get(id)??0;
   if(incoming>1)counter('sharedIncoming');
   const role=k==='null'?'literalNull':k==='typed'&&chain==='terminal'?'localDefinition':null;
   const shifted=[-4,-2,2,4].map(d=>{
     const q=read(a+d),p=read(j.start+d);
     const raw=q?.[0]===next&&q[1]===z-a;
     return [raw,Boolean(raw&&p?.[0]===id&&p[1]===j.end-j.start&&n.start+d>=0&&xt.readInt16BE(n.start+d)===80)];
   });
   assert(!shifted.some(x=>x[1]));
   rows.push([id,a,z,next,k,chain,visited.size,incoming,rooted.has(id),role,shifted]);
 }
 return {counts,worlds:worlds.length,rootStatus:path?.[0]??null,rootReach:rooted.size,rows};
}
