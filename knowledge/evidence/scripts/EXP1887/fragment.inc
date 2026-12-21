function inspect(xt,g){
 const by=new Map(g.nodes.map(n=>[n.index,n]));
 const S=new Map(g.spans.filter(s=>s.node).map(s=>[s.node+':'+s.label,s]));
 const I=g.spans.filter(s=>s.label==='node_index');
 assert.equal(I.length,g.nodes.length);
 const ids=new Map(g.nodes.map((n,i)=>[n.index,I[i]]));
 const f=(n,k)=>S.get(n.index+':'+n.name+'.'+k);
 function pointer(a){
    if(a<0||a+2>xt.length)return null;
    const h=xt.readInt16BE(a);
    if(h>0)return [h-1,2];
    if(!h||a+4>xt.length)return null;
    const l=xt.readInt16BE(a+2);return l>0?[l*32767-h-1,4]:null;
 }
 function bind(n,d=0){
   const s=ids.get(n.index), p=pointer(s.start+d);
   return xt.readInt16BE(n.start+d)===n.type&&p?.[0]===n.index&&p[1]===s.end-s.start;
 }
 function read(n,k){
    const s=f(n,k);if(!s){assert(!Object.hasOwn(n.values,k));return null;}
    assert(bind(n)&&s.start>=n.start&&s.end<=n.end);
    const z=s.end-s.start;
    const valueAt=a=>{
       if(a<n.start||a+z>n.end)return null;
       if(s.kind==='p'){const p=pointer(a);return p?.[1]===z?p[0]:null;}
       if(s.kind==='d'&&z===4)return xt.readInt32BE(a);
       if((s.kind==='u'||s.kind==='l')&&z===1)return xt[a];
       throw Error(s.label+' '+s.kind+' '+z);
    };
    const q=valueAt(s.start), v=n.values[k];
    assert.equal(q,typeof v==='boolean'?Number(v):v);
    const shifts=[-4,-2,2,4].map(d=>valueAt(s.start+d)===q&&s.start+d>=n.start&&n.start+d>=0&&bind(n,d));
    assert(!shifts.some(Boolean));return [q,s.start,s.end];
 }
 const lists=g.nodes.filter(n=>n.type===70), blocks=g.nodes.filter(n=>n.type===74), bodies=g.nodes.filter(n=>n.type===12);
 const all=[];
 for(const L0 of lists){
    const l=L0.values, owner=by.get(l.owner);
    const back=owner?.type===12?read(owner,'attribute_chains'):null;
    const base={list:L0.index, owner:owner?.name??(l.owner?'outside':'null'),
         body:owner?.index??null, directBody:back?.[0]===L0.index,
         backlinkAt:back?.slice(1)??null,
         shape:['list_type','list_length','block_length','list_block','finger_block','finger_index','notransmit'].map(k=>read(L0,k))};
    const chain=[],seen=new Set();
    let start=1,t=l.list_block, why=null;
    while(t&&!seen.has(t)){
      const x=by.get(t);
      if(x?.name!=='POINTER_LIS_BLOCK'){why=x?.name??'missing block';break;}
      seen.add(t);
      const k=x.values, data=f(x,'entries');
      if(k.entries.length){
        assert(data&&data.start>=x.start&&data.end<=x.end&&data.kind==='p');
        let at=data.start;
        for(const v of k.entries){const p=pointer(at);assert(p?.[0]===v);at+=p[1];}
        assert(at===data.end);
      }
      const heads=k.entries.slice(0,k.n_entries).map(id=>{
         const a=by.get(id), def=by.get(a?.values.definition);
         return a?.type===81&&def?.type===80&&read(a,'previous_of_type')?.[0]===0?def.index:null;
      });
      chain.push({index:t, firstLogical:start, lastLogical:start+k.n_entries-1,
          actualTypedHeads:heads.filter(Boolean).length,
          distinctTypedHeads:new Set(heads.filter(Boolean)).size === k.n_entries,
          roles:['n_entries','next_block','index_map_offset'].map(key=>read(x,key)), allocated:k.entries.length,
          spare:k.entries.slice(k.n_entries).filter(Boolean).length});
      start+=k.n_entries;t=k.next_block;
    }
    if(t&&!why)why='block cycle';
    const matches=chain.filter(b=>b.index===l.finger_block);
    const head=matches.length===1?matches[0]:null;
    const f0=l.finger_index;
    all.push({...base,chain,why,exactCount:start-1===l.list_length,
       matchesFirst:head?f0===head.firstLogical:null,inRange:head?f0>=head.firstLogical&&f0<=head.lastLogical:null});
 }
 return {totals:[bodies.length,lists.length,blocks.length],lists:all};
}
