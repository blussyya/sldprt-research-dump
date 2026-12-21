 const indices=g.spans.filter(s=>s.label==='node_index');
 assert(indices.length===g.nodes.length);
 const idx=new Map(g.nodes.map((n,i)=>[n.index,indices[i]]));
 const head=[],unknown=[];
 function capture(n,key,role,expected){
   const s=spans.get(n.index+':'+n.name+'.'+key);
   assert(s&&s.start>=n.start&&s.end<=n.end);
   const j=idx.get(n.index),r=pointer(xt,j.start);
   assert(xt.readInt16BE(n.start)===n.type&&r?.[0]===n.index&&r[1]===j.end-j.start);
   const f=at=>{
     if(at<n.start||at+s.end-s.start>n.end)return null;
     if(s.kind==='p'){
       const p=pointer(xt,at);return p?.[1]===s.end-s.start?p[0]:null;
     }
     if(s.kind==='d'&&s.end-s.start===4)return xt.readInt32BE(at);
     if(s.kind==='u'&&s.end-s.start===1)return xt[at];
     if(s.kind==='l'&&s.end-s.start===1)return xt[at];
     if(s.kind==='c'&&s.end-s.start===1)return String.fromCharCode(xt[at]);
     throw Error('unsupported checked header width');
   };
   const value=f(s.start);
   assert.equal(value,typeof expected==='boolean'?Number(expected):expected);
   const shifts=[-4,-2,2,4].map(q=>[q,f(s.start+q)===value,(()=>{
      const p=pointer(xt,j.start+q);
      return n.start+q>=0&&xt.readInt16BE(n.start+q)===n.type&&p?.[0]===n.index&&p[1]===j.end-j.start;
   })()]);
   assert(!shifts.some(([,a,b])=>a&&b));
   (role?head:unknown).push([n.index,key,s.start,s.end,value,role,shifts]);
 }
 for(const [k,role,v] of [
   ['owner','attributeRosterOwner',body.index],['next','literalNullNextRoster',0],['previous','literalNullPreviousRoster',0],
   ['list_type','storedAttributeRosterType4',4],['list_length','occupiedHeadCount',heads.length],
   ['block_length','allocatedEntryCapacity',ranges.length],['finger_block','sameTypedEntryBlockAlias',block.index],
   ['list_block','typedEntryBlock',block.index]])capture(list,k,role,v);
 capture(block,'n_entries','occupiedHeadCount',heads.length);
 capture(block,'next_block','literalNullNextBlock',0);
 for(const [n,ks] of [[list,['finger_index','notransmit']],[block,['index_map_offset']]]){
   for(const k of ks)if(Object.hasOwn(n.values,k))capture(n,k,null,n.values[k]);
 }
