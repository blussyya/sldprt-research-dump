function inspect(xt,g){
 const by=new Map(g.nodes.map(n=>[n.index,n])),spans=new Map(g.spans.map(r=>[r.node+':'+r.label,r]));
 const refs=new Map();
 for(const n of g.nodes)for(const p of n.pointers){
   if(!refs.has(p.target))refs.set(p.target,[]);
   refs.get(p.target).push([n.name,n.index,p.field]);
 }
 const bodies=g.nodes.filter(n=>n.name==='BODY'),lists=g.nodes.filter(n=>n.name==='LIST'),blocks=g.nodes.filter(n=>n.name==='POINTER_LIS_BLOCK');
 const attributes=g.nodes.filter(n=>n.name==='ATTRIBUTE');
 assert(bodies.length===1&&lists.length===1&&blocks.length===1);
 const [body]=bodies,[list]=lists,[block]=blocks;
 const l=list.values,b=block.values;
 if(!(body.values.attribute_chains===list.index&&l.owner===body.index&&l.list_type===4&&
      l.list_block===block.index&&l.finger_block===block.index&&l.list_length===b.n_entries&&
      !l.next&&!l.previous&&!b.next_block&&b.entries.length===l.block_length&&
      l.list_length>0&&l.list_length<l.block_length))return {refusal:'incompleteListOwner'};
 const rootRefs=refs.get(list.index),blockRefs=refs.get(block.index);
 assert.deepEqual(rootRefs, [['BODY',body.index,'attribute_chains']]);
 assert.deepEqual(blockRefs,[['LIST',list.index,'finger_block'],['LIST',list.index,'list_block']]);
 const span=spans.get(block.index+':POINTER_LIS_BLOCK.entries');
 assert(span&&span.kind==='p');
 const lenSpan=spans.get(block.index+':POINTER_LIS_BLOCK.n_entries'),countSpan=spans.get(list.index+':LIST.list_length'),
    capSpan=spans.get(list.index+':LIST.block_length');
 assert(lenSpan&&countSpan&&capSpan);
 for(const [r,v] of [[lenSpan,b.n_entries],[countSpan,l.list_length],[capSpan,l.block_length]])assert(r.end-r.start===4&&xt.readUInt32BE(r.start)===v);
 const allHeads=attributes.filter(n=>n.values.previous_of_type===0),heads=[];
 const chains=new Set(),checked=new Set(),sameType=new Set();
 function pointer(buf,at){
   if(at<0||at+2>buf.length)return null;
   const r=buf.readInt16BE(at);
   if(r===0)return null;
   if(r>0)return [r-1,2];
   if(at+4>buf.length)return null;
   const q=buf.readInt16BE(at+2);
   return q>0?[q*32767-r-1,4]:null;
 }
 const ranges=[],shifts=[];
 let at=span.start;
 for(const [i,v] of b.entries.entries()){
   const raw=pointer(xt,at);
   assert(raw&&raw[0]===v);
   const width=raw[1],kind=i<b.n_entries?'definitionChainHead':'spareNull';
   if(i<b.n_entries){
     const h=by.get(v),def=by.get(h?.values.definition);
     if(h?.name!=='ATTRIBUTE'||def?.name!=='ATTRIB_DEF'||h.values.previous_of_type!==0||sameType.has(def.index))return {refusal:'nonheadOrDuplicateDefinition'};
     heads.push(v);sameType.add(def.index);
     let old=0,q=v,members=0;
     while(q){
       const a=by.get(q),value=a?.values;
       if(a?.name!=='ATTRIBUTE'||value.definition!==def.index||value.previous_of_type!==old||checked.has(q)||!by.get(value.owner))return {refusal:'incompleteDefinitionChain'};
       checked.add(q);old=q;q=value.next_of_type;members++;
     }
     chains.add(def.index);
     assert(members);
   }else if(v!==0||width!==2||xt.readUInt16BE(at)!==1)return {refusal:'nonnullSpare'};
   const shifted=[-4,-2,2,4].flatMap(n=>at+n>=span.start&&at+n+width<=span.end?[[n,pointer(xt,at+n)?.join(':')===raw.join(':')]]:[]);
   shifts.push(...shifted.map(x=>[kind,...x]));
   ranges.push([at,at+width,kind]);
   at+=width;
 }
 assert(at===span.end);
 const allLocal=checked.size===attributes.length&&allHeads.length===heads.length&&allHeads.every(h=>heads.includes(h.index));
 const roots=attributes.filter(n=>n.values.previous_of_type===0).map(n=>n.index);
 const sameOrder=roots.every((n,i)=>n===heads[i])&&roots.length===heads.length;
 const ascendingDef=heads.map(h=>by.get(h).values.definition).every((n,i,a)=>!i||a[i-1]<n);
 if(!allLocal)return {refusal:'otherDefinitionChains',listed:checked.size,attrs:attributes.length};
 return {owner:body.index,list:list.index,block:block.index,counts:[b.n_entries,l.block_length,attributes.length],
    countOffsets:[lenSpan.start,countSpan.start,capSpan.start],allLocal,sameOrder,ascendingDef,
    shift:[shifts.filter(r=>r[0]==='definitionChainHead').length,shifts.filter(r=>r[0]==='definitionChainHead'&&r[2]).length,
    shifts.filter(r=>r[0]==='spareNull').length,shifts.filter(r=>r[0]==='spareNull'&&r[2]).length],ranges};
}
