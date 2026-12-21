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
 const w=g.nodes.filter(n=>n.type===101), ts=g.nodes.filter(n=>n.type===100);
 assert(w.length<=1);
 const [world]=w, root=world?read(world,'transform'):null;
 assert(!ts.length||root?.[0]);
 const txids=new Set(ts.map(n=>n.index)), seen=new Set();
 let i=root?.[0]??0, prev=0;
 while(i){
     const n=by.get(i);
     assert(txids.has(i)&&!seen.has(i)&&read(n,'owner')[0]===world.index&&read(n,'previous')[0]===prev);
     seen.add(i);
     prev=i;i=read(n,'next')[0];
 }
 assert(seen.size===txids.size);
 const from=new Map(ts.map(n=>[n.index,[]]));
 for(const n of g.nodes)for(const p of n.pointers){
    if(from.has(p.target))from.get(p.target).push([n.index,n.name,p.field]);
 }
 const bytes=Buffer.alloc(8), mask=(1n<<52n)-1n, U=1n<<1074n;
 function exact(v){
   assert(Number.isFinite(v));
   bytes.writeDoubleBE(v);const q=bytes.readBigUInt64BE(), e=Number((q>>52n)&2047n);
   const k=e?((q&mask)|(1n<<52n))<<BigInt(e-1):(q&mask);
   return q>>63n?-k:k;
 }
 const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0n);
 function f64(n,k){
    const a=f(n,k), vals=[n.values[k]].flat(), raw=[];
    if(!a){assert(!Object.hasOwn(n.values,k));return null;}
    assert(bind(n)&&a.start>=n.start&&a.end<=n.end&&a.end-a.start===8*vals.length);
    for(let i=0;i<vals.length;i++){const j=a.start+8*i, q=xt.readDoubleBE(j), v=vals[i];
       assert(v===null?xt.readBigUInt64BE(j)===0xc2bc928f996e0000n:Object.is(q,v));
       raw.push(v===null?null:exact(v));
    }
    return [a.start,a.end,raw];
 }
 const bodySources=g.nodes.filter(n=>n.type===12).map(n=>{
    const v=read(n,'ref_instance');
    return [n.index,v?.[0]??null,by.get(v?.[0])?.name??null];
 });
 const translations=new Map();
 const detailed=ts.map(n=>{
    const R=f64(n,'rotation_matrix'), T=f64(n,'translation_vector'), S=f64(n,'scale'),
        V=f64(n,'perspective_vector'), F=read(n,'flag');
    const rs=R?.[2]??[];
    translations.set(n.index,T?.[2]??null);
    const M=[rs.slice(0,3),rs.slice(3,6),rs.slice(6,9)];
    const ok=rs.length===9&&!rs.includes(null);
    const identity=ok&&rs.every((x,i)=>x===(i%4?0n:U));
    const unit=ok&&M.every((a,i)=>M.every((b,j)=>dot(a,b)===(i===j?U*U:0n)));
    const det=ok?rs[0]*(rs[4]*rs[8]-rs[5]*rs[7])-rs[1]*(rs[3]*rs[8]-rs[5]*rs[6])+rs[2]*(rs[3]*rs[7]-rs[4]*rs[6]):null;
    const cls=[identity,unit,det===null?null:det>0n?1:det<0n?-1:0,
         T?.[2].includes(null)?null:T?.[2].every(v=>v===0n)??null,
         S?.[2][0]===null?'literalNull':!S?'absent':S[2][0]===U?'unit':S[2][0]===0n?'zero':'other',
         !V?'absent':V[2].every(v=>v===null)?'literalNull':V[2].includes(null)?'mixedNull':V[2].every(v=>v===0n)?'zero':'other'];
    return [n.index,[R,T,S,V].map(v=>v?.slice(0,2)??null),F,cls,from.get(n.index)];
 });
 const chain=[...seen];
 const same=(a,b,sgn)=>a?.length===3&&b?.length===3&&a.every((x,i)=>x!==null&&b[i]!==null&&x===sgn*b[i]);
 const pairs=[];
 for(let a=0;a<chain.length;a++){
     const A=translations.get(chain[a]), opposite=[], duplicate=[];
     for(let b=0;b<chain.length;b++)if(a!==b){
         const B=translations.get(chain[b]);
         if(same(A,B,-1n))opposite.push(b);
         if(same(A,B,1n))duplicate.push(b);
     }
     pairs.push([a,opposite,duplicate]);
 }
 const rows=[], counts={};
 const kinds=new Set([19,100,101]);
 for(const n of g.nodes){
    if(!kinds.has(n.type))continue;
    const fields=n.type===19?['body','shell','frame']:n.type===100?['owner','next','previous']:['transform'];
    const out={};
    for(const k of fields){
       const raw=read(n,k);
       const v=raw?.[0]??null;
       const t=v?by.get(v):null;
       out[k]=raw?[...raw,v===0?'literalNull':t?.name??'outside']:null;
       bump(counts,n.type+':'+k+':'+(out[k]?.at(-1)??'absent'));
    }
    if(n.type!==19||out.frame?.[0])rows.push([n.type,n.index,out]);
 }
 return {counts, rows, bodySources, detailed, chain, pairs};
}
