function atlas(xt,g){
 const N=new Map(g.nodes.map(n=>[n.index,n])),S=new Map(g.spans.map(q=>[q.node+':'+q.label,q]));
 const ids=g.spans.filter(q=>q.label==='node_index');
 assert(ids.length===g.nodes.length);
 const I=new Map(g.nodes.map((n,i)=>[n.index,ids[i]]));
 function p(a){
   if(a<0||a+2>xt.length)return null;
   const q=xt.readInt16BE(a);
   if(q>0)return [q-1,2];
   if(!q||a+4>xt.length)return null;
   const r=xt.readInt16BE(a+2);return r>0?[r*32767-q-1,4]:null;
 }
 function typed(n){
   const i=I.get(n.index),r=p(i.start);
   return xt.readInt16BE(n.start)===n.type&&r?.[0]===n.index&&r[1]===i.end-i.start;
 }
 function field(n,k){
   const s=S.get(n.index+':'+n.name+'.'+k);
   if(!s)return null;
   const r=p(s.start);
   assert(typed(n)&&s.kind==='p'&&s.start>=n.start&&s.end<=n.end&&r&&r[0]===n.values[k]&&r[1]===s.end-s.start);
   return [s.start,s.end,r[0]];
 }
 const defs=new Map(), sigs=new Map(), names=new Map();
 for(const n of g.nodes)if(n.type===80){
   const f=field(n,'next'),id=N.get(field(n,'identifier')?.[2]);
   const k=id?.type===79&&typed(id)?S.get(id.index+':ATT_DEF_ID.string'):null;
   assert(f&&k&&k.end-k.start===id.length);
   const raw=['actions','legal_owners','fields'].map(k=>{
     const a=S.get(n.index+':ATTRIB_DEF.'+k);assert(a);
     return xt.subarray(a.start,a.end).toString('hex');
   });
   const sig=JSON.stringify([xt.subarray(k.start,k.end).toString('hex'),raw]);
   defs.set(n.index,{f,sig,type:n.type,start:n.start,at:I.get(n.index).start});
   const name=JSON.parse(sig)[0],sameName=names.get(name)??[];
   sameName.push(n.index);names.set(name,sameName);
   const seen=sigs.get(sig)??[];seen.push(n.index);sigs.set(sig,seen);
 }
 const W=g.nodes.filter(n=>n.type===101),root=W.length===1?field(W[0],'attrib_def'):null;
 const seq=[], seen=new Set();let x=root?.[2]??null;
 while(x&&defs.has(x)&&!seen.has(x)){
   seen.add(x);seq.push(x);x=defs.get(x).f[2];
 }
 return {defs,sigs,names,seq,complete:!!root&&x===0&&seq.length===defs.size,N,p,typed};
}
const snap=new Map();
function inspect(xt,g,t,proof){
 const local=atlas(xt,g),B=ordinary(proof);
 const counts={},rows=[];
 const add=k=>bump(counts,k);
 let primary=null;
 if(B.bytes){
  primary=atlas(B.bytes,B.g);
  B.complete=primary.complete;
  B.n=primary.defs.size;
  if(!primary.complete)primary=null;
 }
 for(const [n,a] of local.defs){
   const [lo,hi,x]=a.f,b=local.defs.get(x);
   const kind=!x?'null':b?'localTyped':local.N.has(x)?'wrongTargetType':'unresolved';
   add(kind);add('width'+(hi-lo));
   let match='noCompletePrimary',role=null;
   if(primary){
     const ps=primary.sigs.get(a.sig)??[];
     if(ps.length!==1||local.sigs.get(a.sig).length!==1){
       match='sourceSignatureAmbiguousOrMissing';
       const here=local.sigs.get(a.sig).length, name=JSON.parse(a.sig)[0], pi=primary.names.get(name)??[];
       if(here>1||ps.length>1)add('negativeDuplicateStrictSignature');
       else if(!pi.length)add('negativeIdentifierMissingInOrdinaryRoster');
       else{
         add(pi.length>1?'negativeDuplicateIdentifierNoExactDefinition':'negativeSameIdentifierDifferentDefinition');
         const diffs=pi.map(i=>JSON.parse(primary.defs.get(i).sig)[1]).map(q=>q.map((v,i)=>v!==JSON.parse(a.sig)[1][i]));
         for(const [j,k] of ['Actions','LegalOwners','FieldKinds'].entries())if(diffs.every(a=>a[j]))add('negativeAlwaysDiffers'+k);
       }
     }
     else{
       const [j]=ps, q=primary.defs.get(j).f[2], target=primary.defs.get(q);
       if(!x&&q===0){match='sameTerminal';role='localAttribDef.nextCheckedTerminalNull';}
       else if(b&&target&&b.sig===target.sig&&primary.sigs.get(b.sig)?.length===1&&local.sigs.get(b.sig)?.length===1){
         match='sameAdjacentDefinition';role='localAttribDef.nextCheckedLocalDefinition';
       }else if(kind==='unresolved')match='unresolvedLocalPointer';
       else match='primaryOrderOrTargetDiffers';
     }
   }
   add(match);
   const control=role?[-4,-2,2,4].map(d=>{
     const z=local.p(lo+d);
     return !!(z&&z[0]===x&&z[1]===hi-lo&&local.p(a.at+d)?.[0]===n&&
       a.start+d>=0&&xt.readInt16BE(a.start+d)===a.type);
   }):null;
   assert(!control?.some(Boolean));
   rows.push([n,lo,hi,x,kind,match,role,control]);
 }
 return {counts,rows,primary:{state:B.state,complete:B.complete??false,digest:B.digest??null,size:B.n??null}};
}
