function inspect(xt,g){
 const N=new Map(g.nodes.map(n=>[n.index,n])), spans=new Map(g.spans.map(s=>[s.node+':'+s.label,s]));
 const counts={},edges=[],support=[],C=k=>bump(counts,k);
 const span=(n,k)=>spans.get(n.index+':'+n.name+'.'+k);
 function ptr(n,k){
   const s=n&&span(n,k);
   if(!s||s.kind!=='p')return null;
   const a=xt.readInt16BE(s.start);
   const b=a<0?xt.readInt16BE(s.start+2):0;
   assert(s.end-s.start===(a<0?4:2));
   assert(a!==0&&(a>0||b>0));
   const v=a<0?b*32767-a-1:a-1;
   assert(v===n.values[k]);
   return v===0&&a!==1?null:v;
 }
 const to=(n,k)=>N.get(ptr(n,k)), owners=new Map();
 const rawMembers=new Map();
 for(const a of g.nodes)if(a.type===81){
   const b=to(a,'owner');
   if(b?.type!==12)continue;
   const def=to(a,'definition'),id=to(def,'identifier');
   if(def?.name!=='ATTRIB_DEF'||!id||Array.from(id.values.string??[]).join('')!=='BODY_IN_LIGHTWEIGHT_PERM')continue;
   const f=span(a,'fields');
   if(!f)continue;
   let cursor=f.start;
   const refs=[];
   for(const expected of a.values.fields){
     assert(cursor+2<=f.end);
     const lo=xt.readInt16BE(cursor);cursor+=2;
     assert(lo!==0);
     let target=lo-1;
     if(lo<0){assert(cursor+2<=f.end);const hi=xt.readInt16BE(cursor);cursor+=2;assert(hi>0);target=hi*32767-lo-1;}
     assert(target===expected);
     if(target)refs.push(target);
   }
   assert(cursor===f.end);
   const n=refs.length===1?N.get(refs[0]):null;
   if(n?.type!==82||n.values.values.length!==1)continue;
   const v=span(n,'values');
   assert(v&&v.end-v.start===4);
   const value=xt.readInt32BE(v.start);
   assert(value===n.values.values[0]);
   if(!rawMembers.has(b.index))rawMembers.set(b.index,new Set());
   rawMembers.get(b.index).add(value);
 }
 for(const b of L.bodies(g))if(b.member===1&&rawMembers.get(b.ptr)?.size===1&&rawMembers.get(b.ptr).has(1))owners.set(b.ptr,b);
 const finCount=new Map();
 for(const n of g.nodes)if(n.type===17){
   const k=n.values.edge;finCount.set(k,(finCount.get(k)??0)+1);
 }
 function ownFace(f,b){
   const l=to(f,'loop'),face=to(l,'face');
   if(l?.type!==15||face?.type!==14||![to(face,'shell'),to(face,'front_shell')].some(s=>s?.type===13&&ptr(s,'body')===b))return null;
   const seen=new Set();let x=to(l,'fin');
   while(x?.type===17&&!seen.has(x.index)){
     seen.add(x.index);
     const y=to(x,'forward');
     if(ptr(x,'loop')!==l.index||y?.type!==17||ptr(y,'backward')!==x.index)return null;
     x=y;
   }
   return x?.index===ptr(l,'fin')&&seen.has(f.index)?face:null;
 }
 function vec(n,k){
   const s=span(n,k);
   assert(s&&s.end-s.start===24&&s.start>=n.start&&s.end<=n.end);
   const v=xt.subarray(s.start,s.end);
   return [0,8,16].every(i=>Number.isFinite(v.readDoubleBE(i))&&v.readBigUInt64BE(i)!==0xc2bc928f996e0000n)?v:null;
 }
 function point(n,b){
   const v=to(n,'vertex'),p=to(v,'point');
   return v?.type===18&&ptr(v,'owner')===b&&p?.type===29&&ptr(p,'owner')===v.index?p:null;
 }
 for(const e of g.nodes)if(e.type===16&&ptr(e,'curve')===0){
   C('nullPrimary');const b=ptr(e,'owner');
   if(!owners.has(b)){C('memberNotExplicit');continue;}
   C('explicitMemberNullPrimary');
   const a=to(e,'fin'),p=to(a,'other');
   if(a?.type!==17||p?.type!==17||a.index===p.index||ptr(p,'other')!==a.index||
      ptr(a,'edge')!==e.index||ptr(p,'edge')!==e.index||finCount.get(e.index)!==2){C('reciprocalRefusal');continue;}
   C('reciprocalEdges');const out=[];
   for(const [f,q] of [[a,p],[p,a]]){
     const t=to(f,'curve');
     if(t?.type!==133||ptr(t,'owner')!==f.index){C('trimRefusal');continue;}
     const face=ownFace(f,b),sp=to(t,'basis_curve');
     const host=to(face,'surface');
     if(!face||sp?.name!=='SP_CURVE'||!host||ptr(sp,'surface')!==host.index){C('faceOrSupportRefusal');continue;}
     const F=point(f,b),Q=point(q,b),raw1=vec(t,'point_1'),raw2=vec(t,'point_2');
     const v=F&&vec(F,'pvec'),w=Q&&vec(Q,'pvec');
     const eq=(x,y)=>x&&y?x.equals(y):null;
     const open=['loop','forward','backward','curve'].every(k=>ptr(q,k)===0);
     if(open)C('literalOpenPeer');
     C('ownedTrim');
     const comparisons=[eq(raw1,v),eq(raw2,w),eq(raw1,w),eq(raw2,v)];
     C('sourceOrder '+comparisons.slice(0,2).map(String).join('/'));
     if(comparisons[2]&&comparisons[3]){
       const fields=host.name==='PLANE'?['pvec','normal','x_axis']:host.name==='CYLINDER'?['pvec','axis','x_axis','radius']:[];
       const raw=fields.map(k=>{
         const a=span(host,k);assert(a&&a.start>=host.start&&a.end<=host.end&&a.end-a.start===(k==='radius'?8:24));
         return xt.subarray(a.start,a.end).toString('hex');
       });
       const rawPoints=[raw1,raw2].map(b=>b.toString('hex'));
       support.push([e.index,f.index,t.index,host.index,host.name,fields,raw,rawPoints]);
     }
     out.push([f.index,q.index,t.index,sp.index,face.index,host.index,host.name,F?.index??null,Q?.index??null,span(t,'point_1').start,span(t,'point_2').start,comparisons,open]);
   }
   if(out.length){C('confirmedEdges');edges.push([e.index,b,span(e,'curve').start,out]);}
 }
 return {counts,edges,support};
}
