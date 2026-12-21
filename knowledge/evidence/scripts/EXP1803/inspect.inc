function inspect(xt,g){
 const N=new Map(g.nodes.map(n=>[n.index,n])),sp=new Map(g.spans.map(s=>[s.node+':'+s.label,s])),C={};
 const family=['owner','next','previous','child','ref_instance','boundary_mesh','boundary_polyline','boundary_lattice','mesh','polyline','lattice','key','index_map','node_id_index_map','schema_embedding_map','mesh_offset_data'];
 const post=new Map([['edge',16],['vertex',18],['shell',13],['point',29],['boundary_point',29]]);
 for(const k of ['curve','boundary_curve'])post.set(k,new Set([30,31,32,38,133,134,137]));
 for(const k of ['surface','boundary_surface'])post.set(k,new Set([50,51,52,53,54,56,59,60,67,68,124]));
 const shapes=[...post.keys()];
 const indexList=g.spans.filter(x=>x.label==='node_index');
 assert(indexList.length===g.nodes.length);
 const index=new Map(g.nodes.map((n,i)=>[n.index,indexList[i]])),rows=[];
 function bindBody(n){
   const q=index.get(n.index),v=word(q.start);
   assert(xt.readInt16BE(n.start)===12&&q.value===n.index&&v&&v[0]===n.index&&v[1]===q.end-q.start);
   return q;
 }
 function word(a){
  if(a<0||a+2>xt.length)return null;const z=xt.readInt16BE(a);
  if(!z)return null;if(z>0)return [z-1,2];if(a+4>xt.length)return null;
  const b=xt.readInt16BE(a+2);return b>0?[b*32767-z-1,4]:null;
 }
 function signedOffset(a,w){const z=word(a);return z&&z[1]===w?z:null;}
 function ptr(n,k){
   const s=sp.get(n.index+':'+n.name+'.'+k);
   if(!s)return null;
   assert(s.kind==='p'&&s.start>=n.start&&s.end<=n.end);
   const t=word(s.start);assert(t&&t[0]===n.values[k]&&t[1]===s.end-s.start);
   if(!t[0])assert(t[1]===2&&xt.readUInt16BE(s.start)===1);
   return [s.start,s.end,t[0]];
 }
 function last(n,k){
   const p=ptr(n,k);
   return p===null?null:p[2];
 }
 function belongs(n,t,b){
   if(t==='shell')return last(n,'body')===b;
   const a=N.get(last(n,'owner'));
   if(t==='vertex'||t==='edge')return a?.index===b&&a.type===12;
   if(t==='point')return a?.type===12&&a.index===b;
   if(t==='boundary_point')return a?.type===18&&last(a,'owner')===b&&last(a,'point')===n.index;
   if(t==='curve'||t==='boundary_curve'){
    if(a?.type===12)return a.index===b;
    if(a?.type===16)return last(a,'owner')===b&&last(a,'curve')===n.index;
    if(a?.type===17){
     const e=N.get(last(a,'edge'));
     return e?.type===16&&last(e,'owner')===b&&last(a,'curve')===n.index;
    }
   }
   if(t==='surface'||t==='boundary_surface'){
    if(a?.type===12)return a.index===b;
    if(a?.type===14&&last(a,'surface')===n.index)
      return ['shell','front_shell'].map(k=>N.get(last(a,k))).some(s=>s?.type===13&&last(s,'body')===b);
   }
   return false;
 }
 function follow(b,k,r){
   const t=post.get(k),isType=n=>n&&(typeof t==='number'?n.type===t:t.has(n.type));
   let current=r,prev=0;
   const seen=new Set();
   while(current){
    const n=N.get(current);
    if(!isType(n))return {status:'wrongType',count:seen.size};
    if(seen.has(current))return {status:'repeatNode',count:seen.size};
    if(!belongs(n,k,b))return {status:'owningPointerNotConfirmed',count:seen.size};
    if(k!=='shell'&&last(n,'previous')!==prev)return {status:'backlinkNotConfirmed',count:seen.size};
    seen.add(current);prev=current;current=last(n,'next');
    if(current===null)return {status:'absentNext',count:seen.size};
   }
   if(['edge','vertex','shell'].includes(k)){
     const whole=g.nodes.filter(n=>isType(n)&&belongs(n,k,b));
     if(whole.length!==seen.size||whole.some(n=>!seen.has(n.index)))return {status:'rosterSubset',count:seen.size};
   }
   return {status:'boundRoster',count:seen.size};
 }
 for(const b of g.nodes.filter(n=>n.type===12)){
  const out=[],id=bindBody(b);
  for(const k of [...family,...shapes]){
   const r=ptr(b,k);
   if(r===null){assert(!Object.hasOwn(b.values,k));bump(C,k+'.absent');continue;}
   const dest=N.get(r[2]);let role=r[2]===0?'literalNull':dest?.name??'unresolved';
   let list=null;
   if(shapes.includes(k)&&r[2]!==0)list=follow(b.index,k,r[2]);
   if(list)role+='.'+list.status;
   bump(C,k+'.'+role);
   const controls=[];
   for(const d of [-4,-2,2,4]){
    const a=r[0]+d;if(a<b.start||a+r[1]-r[0]>b.end)continue;
    const t=word(a);
    const test=Boolean(t&&t[0]===r[2]&&t[1]===r[1]-r[0]);
    const int=signedOffset(id.start+d,id.end-id.start);
    const shiftedType=b.start+d>=0&&b.start+d+2<=xt.length?xt.readInt16BE(b.start+d):null;
    controls.push([d,test,Boolean(test&&shiftedType===12&&int&&int[0]===b.index)]);
   }
   out.push([k,r,role,list?.count??null,controls]);
  }
  rows.push([b.index,out]);
 }
 const worlds=[];
 for(const w of g.nodes.filter(n=>n.type===101)){
   const head=ptr(w,'body');
   const owned=g.nodes.filter(n=>n.type===12&&last(n,'owner')===w.index);
   if(!owned.length||!head?.[2])continue;
   let at=head[2],prev=0;
   const seen=new Set(),chain=[];
   let why=null;
   while(at){
     const b=N.get(at);
     if(b?.type!==12||last(b,'owner')!==w.index||last(b,'previous')!==prev||seen.has(at)){
       why='brokenOwnerOrPrevious';break;
     }
     seen.add(at);chain.push(at);prev=at;at=last(b,'next');
     if(at===null){why='absentNext';break;}
   }
   if(!why&&!(owned.length===chain.length&&owned.every(n=>seen.has(n.index))))why='incompleteOwnedSet';
   bump(C,'worldBodyRoster.'+(why||'complete'));
   if(!why) bump(C,'worldBodyRoster.forwardLinks',chain.length-1);
   worlds.push([w.index,head,chain,why,owned.length]);
 }
 return rows.length?{counts:C,rows,worlds}:null;
}
