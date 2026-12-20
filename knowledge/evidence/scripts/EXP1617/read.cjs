const zlib=require('node:zlib');
const codec={inflate:zlib.inflateSync,inflateRaw:zlib.inflateRawSync};
const sentinel=Buffer.alloc(8);sentinel.writeDoubleBE(-3.14158e13);
function readSources(raw,q){
 if(q.sel.selected===null){
   const o=O.read(raw),sources={};
   for(const e of o.entries)
      if(e.type===2&&/^(?:Default|Config-[0-9]+-Body)$/.test(e.name))sources[e.name]=Buffer.from(o.stream(e));
   const selected=P.legacyBody(sources);
   assert(selected);
   return [{role:'legacy',index:0,bytes:Buffer.from(selected.inner)}];
 }
 const a=L.archive(raw),cfg=q.sel.selected;
 const main=a.exact('Config-'+cfg+'-Partition')??(cfg===0?a.exact('Partition'):null);
 const local=a.exact('Config-'+cfg+'-FeatureBodies/LocalBodies');
 const output=[];
 if(main){
   assert(/^(?:Contents\/)?(?:Config-\d+-)?Partition$/i.test(main));
   const d=P.sections(a.read(main),0,codec);
   const result=d.out.flatMap((s,i)=>s.kind==='partition'?[{i,s}]:[])[0];
   // Select the same first parsed primary section as the checked reader.
   if(result)output.push({role:'primary',index:result.i,bytes:Buffer.from(result.s.body)});
 }
 if(local){
   assert(/^(?:Contents\/)?Config-\d+-FeatureBodies\/LocalBodies$/i.test(local));
   const data=a.read(local),G=Buffer.from(P.GUID),segments=[];
   for(let p=data.indexOf(G);p>=4;p=data.indexOf(G,p+1)){
       const z=p+data.readUInt32LE(p-4);
       if(z>data.length)continue;
       const chain=P.sections(data.subarray(0,z),p-4,codec);
       if(!chain.error&&chain.out.length===1&&['partition','plain'].includes(chain.out[0].kind))segments.push(chain.out[0]);
   }
   for(const [i,s]of segments.entries()){
      if(s.kind==='partition'||s.kind==='plain')output.push({role:'local',index:i,bytes:Buffer.from(s.body)});
   }
 }
 return output;
}
function rawOffsets(raw,q){
 const sources=readSources(raw,q),ranges=[];
 let off=0;
 for(const row of sources){
    const p=X.parse(row.bytes,true);
    if(p.error||!p.terminated||p.consumed!==p.total)continue;
    const max=p.nodes.reduce((m,n)=>Math.max(m,n.index),0);
    const spans=new Map(p.spans.filter(s=>s.node).map(s=>[s.node+' '+s.label,s]));
    ranges.push({...row,p,spans,bottom:off,top:off+max});off+=max;
 }
 return ranges;
}
function directWords(ranges,n,row,fields){
 const loc=i=>{const out=ranges.find(s=>s.bottom<i&&i<=s.top);assert(out);return out;};
 const h=loc(n.index);
 assert(h===loc(row.set.index)&&h===loc(row.mult.index));
 const local=i=>i-h.bottom, be=!h.p.header.littleEndian, bytes=h.bytes;
 const field=(i,t)=>{const p=h.spans.get(local(i)+' '+t);assert(p);return p;};
 const count=field(n.index,n.name+'.'+fields[2]),
       knots=field(row.set.index,'KNOT_SET.knots'),mult=field(row.mult.index,'KNOT_MULT.mult');
 assert(count.kind==='d'&&count.end-count.start===4&&knots.kind==='f'&&mult.kind==='n');
 const x=row.nDistinct,k=row.available[0],m=row.available[1];
 const n1=be?bytes.readInt32BE(count.start):bytes.readInt32LE(count.start);
 assert.equal(n1,x);
 assert(knots.end-knots.start===k*8&&mult.end-mult.start===m*2);
 for(let j=0;j<k;j++){
   const v=knots.start+j*8;
   if(j<x)assert(Object.is(be?bytes.readDoubleBE(v):bytes.readDoubleLE(v),knots.value[j]));
   else{
     const got=bytes.subarray(v,v+8);
     const normal=be?got:Buffer.from(got).reverse();
     assert(normal.equals(sentinel)&&knots.value[j]===null);
   }
 }
 for(let j=0;j<m;j++){
   const v=mult.start+j*2,word=be?bytes.readInt16BE(v):bytes.readInt16LE(v);
   assert.equal(word,j<x?mult.value[j]:0);
 }
 return {role:h.role,section:h.index,index:local(n.index),endian:be?'BE':'LE',
         declaredCountOffset:count.start,knotTail:[knots.start+x*8,knots.end],multTail:[mult.start+x*2,mult.end]};
}
function inspect(N, n, key, fields){
 const t=n.values, [p,nVertices,nDistinct,kRef,mRef,periodic,closed]=fields.map(f=>t[f]);
 if(![p,nVertices,nDistinct].every(Number.isSafeInteger)||p<1||nVertices<=p||nDistinct<2||
    ![periodic,closed].every(v=>typeof v==='boolean')) return null;
 const K=N.get(kRef),M=N.get(mRef),k=K?.values.knots,m=M?.values.mult;
 if(K?.name!=='KNOT_SET'||M?.name!=='KNOT_MULT'||!Array.isArray(k)||!Array.isArray(m)){
   return {node:n.index, axis:key, tag:n.name, status:'knot link absent'};
 }
 const base={node:n.index,axis:key,tag:n.name,p,nVertices,nDistinct,periodic,closed,
    set:{index:kRef,start:K.start,end:K.end},mult:{index:mRef,start:M.start,end:M.end}, rational:t.rational};
 function clamped(a,b){
    return a.length===b.length&&a.length>=2&&a.every((x,i)=>Number.isFinite(x)&&(i===0||a[i-1]<x))&&
        b.every(x=>Number.isInteger(x)&&x>=1&&x<=p+1)&&b[0]===p+1&&b.at(-1)===p+1&&
        b.reduce((s,x)=>s+x,0)===nVertices+p+1;
 }
 const x=k.slice(0,nDistinct),y=m.slice(0,nDistinct),dx=k.slice(nDistinct),dy=m.slice(nDistinct);
 const ordinary=k.length===nDistinct&&m.length===nDistinct,
     capacity=dx.length===dy.length&&dx.length>0&&dx.every(q=>q===null)&&dy.every(q=>q===0);
 const old=clamped(k,m),prefix=clamped(x,y);
 const out={...base,available:[k.length,m.length],extras:[dx.length,dy.length],
    extraNull:dx.filter(v=>v===null).length,extraZero:dy.filter(v=>v===0).length};
 if(ordinary)return old?{status:'ordinary full clamped array'}:{...out,status:'ordinary, other layout'};
 if(!capacity||!prefix||periodic||closed)return {...out,status:'extra-capacity guard refused',prefixClamped:prefix};
 return {...out,status:'declared prefix exact',fullArrayWouldPass:old,
    headerCountShifted:[-2,-1,1,2].map(j=>clamped(k.slice(0,nDistinct+j),m.slice(0,nDistinct+j))),
    expanded: y.reduce((s,x)=>s+x,0),
    prefixDigest:hash(Buffer.from(JSON.stringify([x,y]))),
    extrasDigest:hash(Buffer.from(JSON.stringify([dx,dy]))),
    finiteCount: k.filter(Number.isFinite).length,
    positiveMultiplicityCount:m.filter(x=>Number.isInteger(x)&&x>0).length,
    shape:[y[0],y.at(-1)]};
}
const reports=[], refused=[], counts={}, statuses={}, numeric=[];
for(const [group,root]of [['original',ORI],['net',NET]])for(const name of fs.readdirSync(root,{recursive:true}).sort()){
 if(!/\.sldprt$/i.test(name)||name.split(path.sep).some(x=>x==='not-a-part'||x==='.git'))continue;
 const raw=fs.readFileSync(path.join(root,name)),h=hash(raw),q=proof.get(h);
 if(!q||q.group!==group)continue;proof.delete(h);
 const P=graph(raw,q).sourceParsed,N=new Map(P.nodes.map(n=>[n.index,n]));
 const nativeFace = new Map();let direct;
 for(const f of P.nodes.filter(n=>n.name==='FACE')){
   const s=N.get(f.values.surface),p=N.get(s?.values.surface),b=N.get(p?.values.nurbs);
   if(s?.name==='OFFSET_SURF'&&p?.name==='B_SURFACE'&&b?.name==='NURBS_SURF'){
     if(!nativeFace.has(b.index))nativeFace.set(b.index,[]);
     nativeFace.get(b.index).push({face:f.index,basis:p.index,offset:s.index,
        data:p.values.data,nurbs:b.index});
   }
 }
 for(const n of P.nodes){
    let tests=[];
    if(n.name==='NURBS_SURF')tests=['u','v'].map(x=>[x,[x+'_degree','n_'+x+'_vertices','n_'+x+'_knots',x+'_knots',x+'_knot_mult',x+'_periodic',x+'_closed']]);
    if(n.name==='NURBS_CURVE')tests=[['t',['degree','n_vertices','n_knots','knots','knot_mult','periodic','closed']]];
    for(const [key,fields]of tests){
     const row=inspect(N,n,key,fields);
     counts[group]=(counts[group]??0)+1;
     if(!row){statuses[group+':field counts or flags outside guard']=(statuses[group+':field counts or flags outside guard']??0)+1;continue;}
     statuses[group+':'+row.status]=(statuses[group+':'+row.status]??0)+1;
     if(row.status==='declared prefix exact'){
        const faces=nativeFace.get(n.index)??[];
        let data;
        if(faces.length){
          const rawvalues=N.get(faces[0].data)?.values;
          const keys=key==='v'?['original_vint','extended_vint']:['original_uint','extended_uint'];
          const knots=N.get(n.values[key+'_knots']).values.knots.slice(0,row.nDistinct);
          const interval=[knots[0],knots.at(-1)];
          data=keys.map(k=>[k,rawvalues?.[k]?.every((v,i)=>Object.is(v,interval[i]))??false]);
          const control=N.get(n.values.bspline_vertices)?.values.vertices;
          assert(n.values.rational&&n.values.vertex_dim===4&&control?.length===n.values.n_u_vertices*n.values.n_v_vertices*4);
          numeric.push({h,node:n.index,key,rows:n.values.n_u_vertices,cols:n.values.n_v_vertices,degree:n.values.v_degree,
            controls:control,knots,mult:N.get(n.values[key+'_knot_mult']).values.mult.slice(0,row.nDistinct),faces});
        }
        direct??=rawOffsets(raw,q);
        reports.push({h,group,code:q.code,config:q.sel.selected,...row,raw:directWords(direct,n,row,fields),faces,data});
     }else if(row.status==='extra-capacity guard refused')refused.push({h,group,code:q.code,config:q.sel.selected,...row});
    }
 }
}
assert(proof.size===0);
const order=(a,b)=>a.h.localeCompare(b.h)||a.node-b.node||a.axis.localeCompare(b.axis);
const out={counts,statuses,checked:reports.sort(order),refused:refused.sort(order)};
console.log(JSON.stringify(process.env.NUMERIC==='1'?numeric:out));
