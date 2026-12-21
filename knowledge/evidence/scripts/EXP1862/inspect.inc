const residual=new Map(fs.readFileSync(process.env.RESIDUAL,'utf8').trimEnd().split('\n').map(s=>{
 const [h,i,j,r]=JSON.parse(s);return [key(h,i,j),r.filter(x=>x[2].startsWith('FIN.'))];
}));
assert.equal(sha(fs.readFileSync(process.env.RESIDUAL)),process.env.RESIDUAL_SHA);
function inspect(xt,g,t,proof){
 const r=residual.get(key(proof.h,t.stream,t.frame));assert(r);
 if(!r.length)return {accepted:[],refused:[]};
 const N=new Map(g.nodes.map(n=>[n.index,n])),S=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const list=g.spans.filter(s=>s.label==='node_index'),I=new Map(g.nodes.map((n,i)=>[n.index,list[i]]));
 const byRange=new Map(g.spans.filter(s=>s.label.startsWith('FIN.')).map(s=>[[s.start,s.end,s.label].join(':'),s]));
 assert.equal(list.length,g.nodes.length);
 function raw(a){
   if(a<0||a+2>xt.length)return null;
   const l=xt.readInt16BE(a);
   if(l>0)return [l-1,2];
   if(!l||a+4>xt.length)return null;
   const q=xt.readInt16BE(a+2);return q>0?[q*32767-l-1,4]:null;
 }
 function typed(n){
   const z=I.get(n.index),a=raw(z.start);
   return xt.readInt16BE(n.start)===n.type&&a?.[0]===n.index&&a[1]===z.end-z.start;
 }
 function p(n,k){
   if(!n)return null;
   const z=S.get(n.index+':'+n.name+'.'+k);
   if(!z)return null;
   const v=raw(z.start);
   assert(typed(n)&&z.kind==='p'&&z.start>=n.start&&z.end<=n.end&&v?.[0]===n.values[k]&&v[1]===z.end-z.start);
   return v[0];
 }
 const to=(n,k)=>N.get(p(n,k));
 const fins=g.nodes.filter(n=>n.type===17),byEdge=new Map(),byVertex=new Map(),loops=new Map(),vs=new Map();
 const insert=(map,k,n)=>{const a=map.get(k)??[];a.push(n.index);map.set(k,a);};
 for(const n of fins){insert(byEdge,n.values.edge,n);insert(byVertex,n.values.vertex,n);}
 function ring(l){
   if(loops.has(l.index))return loops.get(l.index);
   const f=to(l,'face'),shells=['shell','front_shell'].map(k=>to(f,k)),b=new Set();
   const fail=()=>{loops.set(l.index,null);return null;};
   if(f?.type!==14||shells.some(s=>s?.type!==13))return fail();
   for(const sh of shells){
     const d=p(sh,'body'),r=p(sh,'region');
     if(d){if(N.get(d)?.type!==12)return fail();b.add(d);}
     if(r){
       const reg=N.get(r),rr=to(reg,'body');
       if(reg?.type!==19||rr?.type!==12)return fail();b.add(rr.index);
     }
   }
   if(b.size!==1)return fail();
   const listed=new Set();let k=p(f,'loop');
   while(k&&!listed.has(k)){
     const q=N.get(k);
     if(q?.type!==15||p(q,'face')!==f.index)return fail();
     listed.add(k);k=p(q,'next');
   }
   if(k!==0||!listed.has(l.index))return fail();
   const body=[...b][0],seen=new Set(),head=p(l,'fin');let id=head;
   while(id&&!seen.has(id)){
     const q=N.get(id),n=to(q,'forward'),e=to(q,'edge');
     if(q?.type!==17||p(q,'loop')!==l.index||n?.type!==17||p(n,'backward')!==id||
          e?.type!==16||p(e,'owner')!==body)return fail();
     seen.add(id);id=n.index;
   }
   if(!head||id!==head)return fail();
   const o={f:f.index,body,seen};loops.set(l.index,o);return o;
 }
 function vchain(v){
   if(vs.has(v.index))return vs.get(v.index);
   const all=new Set(byVertex.get(v.index)),seen=new Set(),head=p(v,'fin');
   let n=head;
   while(n&&all.has(n)&&!seen.has(n)){
     seen.add(n);n=p(N.get(n),'next_at_vx');
   }
   const ok=!!head&&seen.size===all.size&&(n===0||n===head);
   vs.set(v.index,ok);return ok;
 }
 const accepted=[],refused=[];
 for(const [a,z,field,kind] of r){
   const s=byRange.get([a,z,field].join(':'));
   assert(s&&s.kind===kind);
   if(s.kind!=='p'){refused.push([a,z,field,'notPointer']);continue;}
   const k=field.split('.')[1],f=N.get(s.node),x=p(f,k),e=to(f,'edge'),q=to(f,'other'),owned=to(e,'owner');
   let role=null,why='edgeOwnerOrPeerUnproved',scope=null;
   if(e?.type===16&&owned?.type===12&&q?.type===17&&q.index!==f.index&&p(q,'other')===f.index&&
      p(q,'edge')===e.index&&byEdge.get(e.index)?.length===2&&[f.index,q.index].includes(p(e,'fin'))){
     const l=to(f,'loop'),m=to(q,'loop');
     const L=l?.type===15?ring(l):null,M=m?.type===15?ring(m):null;
     const linked=!!(L?.seen.has(f.index)&&L.body===owned.index);
     const peerLinked=!!(M?.seen.has(q.index)&&M.body===owned.index);
     const open=peerLinked&&['loop','backward','forward','curve'].every(k=>p(f,k)===0);
     if(linked||open){
       const v=to(f,'vertex');
       const ownedV=v?.type===18&&p(v,'owner')===owned.index;
       const sameV=ownedV&&vchain(v);
       scope=[f.index,q.index,e.index,owned.index,linked?'attached':'unloopedPeer',L?.f??null,M?.f??null];
       why='roleNotIndependentlyBound';
       if(k==='loop')role=linked?'attachedFaceLoop':'unloopedPeerLiteralNullLoop';
       if(k==='forward'||k==='backward')role=linked?'reciprocalLoop'+(k==='forward'?'Forward':'Backward'):'unloopedPeerLiteralNull'+(k==='forward'?'Forward':'Backward');
       if(k==='curve'){
         if(x===0)role=linked?'attachedLiteralNullCurve':'unloopedPeerLiteralNullCurve';
         else if(linked){
           const c=N.get(x),b=c?.type===133?to(c,'basis_curve'):c;
           const f2=N.get(L.f),host=to(f2,'surface');
           if(c&&p(c,'owner')===f.index&&b?.name==='SP_CURVE'&&host&&p(b,'surface')===host.index)role='attachedOwnSupportCurve';
         }
       }
       if(k==='vertex'&&sameV)role='ownedVertexInCompleteFINRoster';
       if(k==='vertex'&&x===0&&p(q,'vertex')===0)role='pairedLiteralNullVertex';
       if(k==='next_at_vx'&&sameV){
         const n=N.get(x);
         if(x===0)role='literalNullVertexRosterTail';
         else if(n?.type===17&&p(n,'vertex')===v.index)role='sameVertexRosterNext';
       }
       if(k==='edge')role='reciprocalPairOwnEdge';
       if(k==='other')role='reciprocalOwnEdgePeer';
     }else why='completeOwnOrPeerLoopUnproved';
   }
   if(!role){refused.push([a,z,field,why,x,scope]);continue;}
   const idx=I.get(f.index),controls=[-4,-2,2,4].map(d=>{
     const j=raw(idx.start+d),v=raw(a+d);
     return !!(v?.[0]===x&&v[1]===z-a&&j?.[0]===f.index&&j[1]===idx.end-idx.start&&
       f.start+d>=0&&xt.readInt16BE(f.start+d)===f.type);
   });
   assert(!controls.some(Boolean));
   accepted.push([a,z,field,x,role,scope,controls]);
 }
 return {accepted,refused};
}
